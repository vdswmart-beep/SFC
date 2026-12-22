Attribute VB_Name = "LsFund"
' ls_fund: macros of the Bloomberg extraction workbook SXXP_ls_fund.xlsm
'
' Layout (read by bloomberg_to_csv.py): one block every 3 columns. Members: month-end in row 1,
' its yyyymmdd text in row 2, the BDS output from row 3. Field sheets and Bench: the ticker
' in row 1, the field in row 2, the BDH output (date, value) from row 3.
'
' The macros only write Bloomberg formulas or turn them into values: Bloomberg then loads the
' new formulas, and you run FreezeValues once nothing shows "Requesting Data" any more.
' Frozen values are never downloaded again.
'
'   First load:  (Members loads on opening) -> FreezeValues -> UpdateUniverse -> FreezeValues
'                (a workbook from before 14/12: UseBicsSectors -> FreezeValues)
'                -> choose sectors in Params -> FillTR -> FreezeValues -> FillPB -> FreezeValues
'                -> FillROE -> FreezeValues -> FillBench -> FreezeValues
'                -> (a workbook from before 22/12: AddFieldSheets)
'                -> FillPE, FillEVEBITDA, FillDY, FillNI, FillCFO, FillTA, each then FreezeValues
'                -> save
'   Every month: AddNewMonths -> FreezeValues -> UpdateUniverse -> FreezeValues
'                -> FillAllFields (new names only, every field sheet) -> FreezeValues -> save
Option Explicit

Private Const STEP_COLS As Long = 3     ' columns between two blocks
Private Const FIRST_ROW As Long = 3     ' first row of every Bloomberg output
Private Const UNIVERSE_LAST As Long = 2501  ' last row of the Universe list
Private Const N_SLOTS As Long = 200          ' ticker slots in each field sheet
' Field sheets and their Bloomberg field (the same as FIELDS in src/bloomberg.py)
Private Const FIELD_SHEETS As String = "TR,PB,ROE,PE,EVEBITDA,DY,NI,CFO,TA"
Private Const NEW_FIELDS As String = "PE=PE_RATIO,EVEBITDA=EV_TO_T12M_EBITDA," & _
    "DY=EQY_DVD_YLD_12M,NI=NET_INCOME,CFO=CF_CASH_FROM_OPER,TA=BS_TOT_ASSET"

' ---------- Freeze: Bloomberg formulas become plain values ----------

Public Sub FreezeValues()
    ' Turn every loaded BDS, BDP and BDH into values, unless some cells are still loading.
    Dim sheetName As Variant, waiting As Long, limits As Long
    For Each sheetName In DataSheets()
        waiting = waiting + CountText(Worksheets(sheetName), "*Requesting*")
        limits = limits + CountText(Worksheets(sheetName), "*Limit*")
    Next sheetName
    If waiting > 0 Then
        MsgBox waiting & " cells still show 'Requesting Data'. Wait, then run FreezeValues again."
        Exit Sub
    End If
    Application.ScreenUpdating = False
    For Each sheetName In DataSheets()
        FreezeSheet Worksheets(sheetName)
    Next sheetName
    Application.ScreenUpdating = True
    MsgBox "Frozen. Cells showing a Bloomberg limit message: " & limits & _
           IIf(limits > 0, " (run the same Fill macro again tomorrow).", ".")
End Sub

Private Sub FreezeSheet(ws As Worksheet)
    ' Replace each Bloomberg formula of a sheet (and the cells it spills into) by its values.
    Dim formulas As Range, cell As Range, target As Range, values As Variant
    On Error Resume Next
    Set formulas = ws.UsedRange.SpecialCells(xlCellTypeFormulas)
    On Error GoTo 0
    If formulas Is Nothing Then Exit Sub
    For Each cell In formulas
        If IsBloomberg(cell.Formula) Then
            Set target = cell
            On Error Resume Next
            If cell.HasSpill Then Set target = cell.SpillingToRange
            On Error GoTo 0
            values = target.Value
            target.Value = values
        End If
    Next cell
End Sub

Private Function IsBloomberg(formula As String) As Boolean
    ' True for a formula that calls BDS, BDP or BDH.
    Dim f As String
    f = UCase(formula)
    IsBloomberg = InStr(f, "BDS(") > 0 Or InStr(f, "BDP(") > 0 Or InStr(f, "BDH(") > 0
End Function

Private Function DataSheets() As Variant
    ' Names of the sheets that hold Bloomberg formulas and exist in this workbook.
    Dim name As Variant, found As String
    For Each name In Split("Members,Universe," & FIELD_SHEETS & ",Bench", ",")
        If SheetExists(CStr(name)) Then found = found & IIf(found = "", "", ",") & name
    Next name
    DataSheets = Split(found, ",")
End Function

Private Function SheetExists(name As String) As Boolean
    ' True if the workbook has a sheet of this name.
    Dim ws As Worksheet
    On Error Resume Next
    Set ws = Worksheets(name)
    On Error GoTo 0
    SheetExists = Not ws Is Nothing
End Function

Private Function CountText(ws As Worksheet, pattern As String) As Long
    ' Count the cells of a sheet whose text matches a pattern such as "*Requesting*".
    CountText = Application.WorksheetFunction.CountIf(ws.UsedRange, pattern)
End Function

' ---------- Universe: every ticker ever a member, with its GICS sector ----------

Public Sub UpdateUniverse()
    ' Add to Universe!A each Members ticker not listed yet, with a BDP of its sector in B.
    Dim members As Worksheet, uni As Worksheet, known As Object
    Dim nextRow As Long, c As Long, r As Long, lastRow As Long, block As Variant
    Dim ticker As String, added As Long
    Set members = Worksheets("Members")
    Set uni = Worksheets("Universe")
    Set known = CreateObject("Scripting.Dictionary")
    nextRow = 2
    Do While uni.Cells(nextRow, 1).Value <> ""
        known(CStr(uni.Cells(nextRow, 1).Value)) = True
        nextRow = nextRow + 1
    Loop
    For c = 1 To LastBlockColumn(members) Step STEP_COLS
        lastRow = members.Cells(members.Rows.Count, c).End(xlUp).Row
        If lastRow < FIRST_ROW + 1 Then lastRow = FIRST_ROW + 1
        block = members.Range(members.Cells(FIRST_ROW, c), members.Cells(lastRow, c)).Value
        For r = 1 To UBound(block, 1)
            ticker = CleanTicker(block(r, 1))
            If ticker <> "" And Not known.Exists(ticker) Then
                If nextRow > UNIVERSE_LAST Then MsgBox "Universe full": Exit Sub
                known(ticker) = True
                uni.Cells(nextRow, 1).Value = ticker
                uni.Cells(nextRow, 2).Formula = SectorFormula(nextRow)
                nextRow = nextRow + 1
                added = added + 1
            End If
        Next r
    Next c
    MsgBox added & " new tickers added to Universe. Wait for their sectors, then FreezeValues."
End Sub

Private Function SectorFormula(r As Long) As String
    ' BDP of the sector of the ticker in Universe!A(r), with the field of Params!B16.
    SectorFormula = "=BDP(A" & r & "&"" Equity"",Params!$B$16)"
End Function

Public Sub UseBicsSectors()
    ' Switch to BICS sectors (Martin, 14/12): Params list and checks, one BDP per ticker.
    Dim p As Worksheet, uni As Worksheet, names As Variant, i As Long, r As Long
    Set p = Worksheets("Params")
    Set uni = Worksheets("Universe")
    p.Range("A16").Value = "Sector field"
    p.Range("B16").Value = "BICS_LEVEL_1_SECTOR_NAME"
    p.Range("A17").Value = "Tickers in Universe"
    p.Range("B17").Formula = "=COUNTA(Universe!A2:A2501)"
    p.Range("A18").Value = "Tickers without a sector"
    p.Range("B18").Formula = "=COUNTIF(Universe!B2:B2501,""#N/A*"")"
    p.Range("A19").Value = "Sector not in the list F2:F12 (must be 0)"
    p.Range("B19").Formula = "=B17-B18-SUM(G2:G12)"
    p.Range("F1").Value = "BICS sector"
    names = Array("Communications", "Consumer Discretionary", "Consumer Staples", "Energy", _
                  "Financials", "Health Care", "Industrials", "Materials", "Real Estate", _
                  "Technology", "Utilities")
    For i = 0 To UBound(names)
        p.Cells(2 + i, 6).Value = names(i)
    Next i
    r = 2
    Do While uni.Cells(r, 1).Value <> ""
        uni.Cells(r, 2).Formula = SectorFormula(r)
        r = r + 1
    Loop
    MsgBox (r - 2) & " sectors requested. Wait, then FreezeValues and check Params!B18:B19."
End Sub

Private Function CleanTicker(value As Variant) As String
    ' Return "NESN SE" from "NESN SE" or "NESN SE Equity"; "" for blanks, numbers and errors.
    CleanTicker = ""
    If VarType(value) <> vbString Then Exit Function
    If Left(value, 1) = "#" Then Exit Function
    CleanTicker = Trim(Replace(value, " Equity", ""))
End Function

Private Function LastBlockColumn(ws As Worksheet) As Long
    ' Column of the last block: the last filled cell of row 1.
    LastBlockColumn = ws.Cells(1, ws.Columns.Count).End(xlToLeft).Column
End Function

' ---------- Full history for tickers that have none yet ----------

Public Sub FillTR()
    FillEmptyBlocks Worksheets("TR")
End Sub

Public Sub FillPB()
    FillEmptyBlocks Worksheets("PB")
End Sub

Public Sub FillROE()
    FillEmptyBlocks Worksheets("ROE")
End Sub

Public Sub FillBench()
    FillEmptyBlocks Worksheets("Bench")
End Sub

Public Sub FillPE()
    FillEmptyBlocks Worksheets("PE")
End Sub

Public Sub FillEVEBITDA()
    FillEmptyBlocks Worksheets("EVEBITDA")
End Sub

Public Sub FillDY()
    FillEmptyBlocks Worksheets("DY")
End Sub

Public Sub FillNI()
    FillEmptyBlocks Worksheets("NI")
End Sub

Public Sub FillCFO()
    FillEmptyBlocks Worksheets("CFO")
End Sub

Public Sub FillTA()
    FillEmptyBlocks Worksheets("TA")
End Sub

Public Sub FillAllFields()
    ' Every month: full history for the names new to the chosen sectors, in every field sheet.
    Dim name As Variant
    For Each name In Split(FIELD_SHEETS, ",")
        If SheetExists(CStr(name)) Then FillEmptyBlocks Worksheets(CStr(name)), False
    Next name
    MsgBox "New names requested in every field sheet. Wait, then FreezeValues."
End Sub

Public Sub AddFieldSheets()
    ' Add the field sheets missing from a workbook built before 22/12 (headers only, no data).
    Dim pair As Variant, parts As Variant, ws As Worksheet, k As Long, c As Long, added As Long
    For Each pair In Split(NEW_FIELDS, ",")
        parts = Split(pair, "=")
        If Not SheetExists(CStr(parts(0))) Then
            Set ws = Worksheets.Add(Before:=Worksheets("Bench"))
            ws.Name = parts(0)
            For k = 0 To N_SLOTS - 1
                c = STEP_COLS * k + 1
                ws.Cells(1, c).Formula = "=IF(Universe!E" & k + 2 & "="""","""",Universe!E" & _
                                         k + 2 & "&"" Equity"")"
                ws.Cells(2, c).Value = parts(1)
            Next k
            added = added + 1
        End If
    Next pair
    MsgBox added & " field sheets added. Then run FillPE, FillEVEBITDA, FillDY, FillNI, FillCFO, FillTA."
End Sub

Private Sub FillEmptyBlocks(ws As Worksheet, Optional tell As Boolean = True)
    ' Write a full-history BDH under every ticker of the sheet whose block is still empty.
    Dim c As Long, ticker As Variant, lastDate As Date, written As Long
    lastDate = LastMonthEnd()
    For c = 1 To LastBlockColumn(ws) Step STEP_COLS
        ticker = ws.Cells(1, c).Value
        If VarType(ticker) = vbString And ticker <> "" And IsEmpty(ws.Cells(FIRST_ROW, c).Value) Then
            ws.Cells(1, c).Value = ticker      ' the ticker stays fixed above its data
            ws.Cells(FIRST_ROW, c).Formula = BdhFormula(ws, c, Worksheets("Params").Range("B2").Value, lastDate)
            written = written + 1
        End If
    Next c
    If tell Then MsgBox written & " series requested in " & ws.Name & ". Wait, then FreezeValues."
End Sub

Private Function LastMonthEnd() As Date
    ' The month-end of the last Members block.
    Dim members As Worksheet
    Set members = Worksheets("Members")
    LastMonthEnd = members.Cells(1, LastBlockColumn(members)).Value
End Function

Private Function BdhFormula(ws As Worksheet, c As Long, fromDate As Date, toDate As Date) As String
    ' Monthly BDH of the block's ticker (row 1) and field (row 2) between two dates.
    Dim extra As String
    If ws.Name = "TR" Then extra = ",""Currency=EUR"""
    BdhFormula = "=BDH(" & ws.Cells(1, c).Address & ",""" & ws.Cells(2, c).Value & """," & _
                 DateText(fromDate) & "," & DateText(toDate) & _
                 ",""Per=M"",""Days=A"",""Fill=P""" & extra & ")"
End Function

Private Function DateText(d As Date) As String
    ' Write a date as an Excel formula: DATE(2026,1,31).
    DateText = "DATE(" & Year(d) & "," & Month(d) & "," & Day(d) & ")"
End Function

' ---------- Every month: add the new month-ends only ----------

Public Sub AddNewMonths()
    ' Add every month-end after the last Members block, up to the last completed month.
    Dim members As Worksheet, c As Long, lastDate As Date, target As Date, d As Date
    Dim sheetName As Variant, added As Long
    Set members = Worksheets("Members")
    c = LastBlockColumn(members)
    lastDate = members.Cells(1, c).Value
    target = DateSerial(Year(Date), Month(Date), 0)
    If lastDate >= target Then MsgBox "Already up to date (" & Format(lastDate, "yyyy-mm-dd") & ").": Exit Sub
    d = lastDate
    Do While d < target
        d = DateSerial(Year(d), Month(d) + 2, 0)
        c = c + STEP_COLS
        members.Cells(1, c).Value = d
        members.Cells(1, c).NumberFormat = "yyyy-mm-dd"
        members.Cells(2, c).Value = "'" & Format(d, "yyyymmdd")
        members.Cells(FIRST_ROW, c).Formula = "=BDS(Params!$B$13,""INDX_MWEIGHT_HIST""," & _
                                              """END_DATE_OVERRIDE=" & Format(d, "yyyymmdd") & """)"
        added = added + 1
    Loop
    For Each sheetName In Split(FIELD_SHEETS & ",Bench", ",")
        If SheetExists(CStr(sheetName)) Then AppendRows Worksheets(sheetName), DateSerial(Year(lastDate), Month(lastDate) + 2, 0), target
    Next sheetName
    MsgBox added & " month-ends added, up to " & Format(target, "yyyy-mm-dd") & _
           ". Wait for Bloomberg, then FreezeValues and UpdateUniverse."
End Sub

Private Sub AppendRows(ws As Worksheet, fromDate As Date, toDate As Date)
    ' Under every block that already holds data, add a BDH of the new months only.
    Dim c As Long, r As Long
    For c = 1 To LastBlockColumn(ws) Step STEP_COLS
        If Not IsEmpty(ws.Cells(FIRST_ROW, c).Value) Then
            r = ws.Cells(ws.Rows.Count, c).End(xlUp).Row + 1
            ws.Cells(r, c).Formula = BdhFormula(ws, c, fromDate, toDate)
        End If
    Next c
End Sub
