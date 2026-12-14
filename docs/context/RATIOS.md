# Ratios of the web app: formulas, and how to change them

The Ratios page reads this file: each `## ` heading is a group of the page and each `### ` a ratio,
spelled exactly like its row. Edit a formula's text here; its computation lives in
`src/ratios.py` and `src/distribution.py`.

## Notation and settings
$r_t$ = the portfolio's return in month $t$ of the period, $b_t$ = the index's, $r_{f,t}$ = the risk-free rate's (0 on Yahoo, 1-month Euribor on Bloomberg); $N$ = the number of months; $m$ = the periods per year (`PERIODS_PER_YEAR` = 12); $\bar{x}$ = an average; $\operatorname{std}$ = a standard deviation with $N - 1$, like `STDEV.S`. Long/short: the total portfolio is the index plus the pocket; long-only: the LONGs alone.
**The window** of every ratio is the period chosen above: year to date, the last 12 months, 3 or 5 years, since start, or one calendar year. That is how to get a ratio over 1, 3 or 5 years.
**The frequency**: the model rebalances every month-end, so its returns are monthly and $m = 12$. With weekly or daily returns (a fund's NAV history, say), the same formulas hold with $m = 52$ or $252$: set `PERIODS_PER_YEAR` in config.py. Volatilities grow with $\sqrt{m}$, average returns with $m$.
**The other settings**, in config.py: `MAR_YR` (minimum acceptable return of Sortino and Omega), `VAR_LEVEL` (confidence of the VaR and CVaR), `EX_ANTE_MONTHS` (window of the ex-ante rows).
**Excel**: `r`, `b` and `rf` are the columns of monthly returns; `;` separates the arguments (`,` in an English-locale Excel).

## Return
### NAV per share (base 100)
**Formula** $\text{NAV} = \dfrac{\text{assets} - \text{liabilities}}{\text{shares}}$; here $100 \prod_{t=1}^{N} (1 + r_t)$ · **Excel** `=100*PRODUCT(1+r)`
**What it says** the value at the end of a share worth 100 at the start: a backtest has no balance sheet, so its NAV follows the returns, net of costs. To follow a fund's value over time.
**To change it** another starting value: replace 100; management fees: subtract them from each $r_t$ (1 % a year: $r_t - 0.01/12$).

### Cumulative return (absolute, total, TWR)
**Formula** $R = \prod_{t=1}^{N} (1 + r_t) - 1 = \dfrac{V_N - V_0}{V_0}$ · **Excel** `=PRODUCT(1+r)-1`
**What it says** the gain or loss of the period, compared with nothing (absolute return). The total return is the same number here: the stocks' returns include their dividends (the Yahoo index's do not). The time-weighted return (TWR) too: it chains the returns between cash flows, $\prod_j (1 + R_j) - 1$, so deposits and withdrawals do not count, and a backtest has none. To judge the manager.
**To change it** the window: the period above. With cash flows: cut the period at each flow and chain the sub-period returns.

### Annualized return
**Formula** $R_{ann} = (1 + R)^{m/N} - 1$ · **Excel** `=(1+R)^(12/N)-1`
**What it says** the same growth as a yearly rate: to compare funds or periods of different lengths. Under 12 months it extrapolates the period.
**To change it** the frequency: $m$ (`PERIODS_PER_YEAR`).

### Annualized arithmetic return
**Formula** $m\,\bar{r}$ · **Excel** `=AVERAGE(r)*12`
**What it says** the average month times 12: the input of the statistics (Sharpe ratio, alpha, t-stat). It is above the compound return when returns vary (by about $\sigma^2/2$): not what the investor earned.
**To change it** the frequency: $m$.

### Excess return over rf (ann.)
**Formula** $m\,\overline{(r - r_f)}$ · **Excel** `=AVERAGE(r-rf)*12`
**What it says** the return above the risk-free rate: the reward for taking risk, the top of the Sharpe ratio.
**To change it** the risk-free rate comes with the data: column `rf` of `bench.csv` (0 on Yahoo, 1-month Euribor on Bloomberg).

### Money-weighted return (monthly plan, ann.)
**Formula** $q$ such that $0 = -\sum_{j=0}^{N-1} \dfrac{1}{(1+q)^{j}} + \dfrac{V_N}{(1+q)^{N}}$, then $(1+q)^m - 1$ · **Excel** `=(1+IRR(flows))^12-1`, or `=XIRR(flows;dates)`
**What it says** the internal rate of return (IRR) that the investor really earns, given when the money came in and out. Here, an investor puts the same amount in at the start of every month and holds it all to the end, so the late months weigh more. With a single deposit at the start, MWR = annualized return.
**To change it** the flows: `mwr` in `src/distribution.py` (a single deposit, or a fund's real subscriptions and redemptions).

### Best month
**Formula** $\max_t r_t$ · **Excel** `=MAX(r)`
**What it says** the best month of the period.

### Worst month
**Formula** $\min_t r_t$ · **Excel** `=MIN(r)`
**What it says** the worst month of the period: the simplest measure of tail risk.

### Positive months (success ratio)
**Formula** $\dfrac{\#\{t : r_t > 0\}}{N}$ · **Excel** `=COUNTIF(r;">0")/COUNT(r)`
**What it says** how often the portfolio gains. Against the index instead: "Months above the index".
**To change it** another threshold: replace 0 (by the risk-free rate, say).

## Risk
### Annualized volatility (absolute risk)
**Formula** $\sigma = \operatorname{std}(r)\,\sqrt{m}$ · **Excel** `=STDEV.S(r)*SQRT(12)`
**What it says** the total risk, rises and falls alike, whatever the benchmark. Per month: drop $\sqrt{m}$.
**To change it** over 1, 3 or 5 years: the period above. Daily or weekly: $m$ = 252 or 52, with returns of that frequency. Recent months weighing more: EWMA or GARCH, on the VaR and CVaR page.

### Downside deviation (ann.)
**Formula** $\sigma_{down} = \sqrt{\dfrac{1}{N}\sum_t \min(r_t - L, 0)^2}\;\sqrt{m}$, $L$ = the minimum acceptable return per month · **Excel** `=SQRT(SUMPRODUCT((r<L)*(r-L)^2)/COUNT(r))*SQRT(12)`
**What it says** the volatility of the bad months only: the bottom of the Sortino ratio.
**To change it** $L$: `MAR_YR` in config.py, a yearly rate divided by $m$ (0 % by default; the risk-free rate to compare with cash).

### Maximum drawdown (drawdown risk)
**Formula** $\text{MDD} = \min_t \text{DD}_t$, with $\text{DD}_t = \dfrac{V_t}{\max_{s \le t} V_s} - 1$; the start counts as a peak · **Excel** a column `=V/MAX(V_start:V)-1`, then `=MIN(...)`
**What it says** the worst fall from a peak to a later trough: the loss of an investor who bought at the worst moment.
**To change it** the window: the period above; the drawdown chart below shows the whole path.

### Current drawdown
**Formula** $\text{DD}_N$ · **Excel** the last value of the drawdown column
**What it says** how far the portfolio stands below its last peak at the end of the period (0 = at a new high).

### Longest drawdown (months)
**Formula** the longest run of months with $\text{DD}_t < 0$ · **Excel** count the consecutive months below the peak
**What it says** how long the losses lasted before a new high: the duration of the drawdown risk. Its depth is the maximum drawdown; its frequency shows on the drawdown chart.

### VaR (1 month, historical)
**Formula** $\text{VaR}_\alpha = -Q_{1-\alpha}(r)$: the $k$-th worst month, $k = \lfloor N(1-\alpha) \rfloor$ (at least 1) · **Excel** `=-SMALL(r;k)`, or `=-PERCENTILE.INC(r;5%)`, which interpolates
**What it says** the loss exceeded in only $1 - \alpha$ of the months (5 % at 95 %). The methods with a volatility (normal law): the VaR and CVaR page.
**To change it** the level: `VAR_LEVEL` (0.99 for the UCITS VaR); the horizon: one period of the returns, a month here.

### CVaR (1 month, historical)
**Formula** $\text{CVaR}_\alpha = -\dfrac{1}{k}\sum_{i=1}^{k} r_{(i)}$: the average of the $k$ worst months · **Excel** `=-AVERAGE(SMALL(r;{1;2}))` for $k$ = 2
**What it says** how bad the bad months are, not only how often they come (expected shortfall): never below the VaR.
**To change it** as the VaR.

## Risk-adjusted
### Sharpe ratio
**Formula** $\text{SR} = \dfrac{\overline{r - r_f}}{\operatorname{std}(r - r_f)}\,\sqrt{m}$ · **Excel** `=AVERAGE(r-rf)/STDEV.S(r-rf)*SQRT(12)`
**What it says** the excess return per unit of total risk: to compare funds. With a constant rate, $\operatorname{std}(r - r_f) = \operatorname{std}(r)$.
**To change it** per month: drop $\sqrt{m}$; the risk-free rate: the data.

### Sortino ratio
**Formula** $\dfrac{m\,(\bar{r} - L)}{\sigma_{down}}$ · **Excel** `=(AVERAGE(r)-L)*12/downside`
**What it says** like the Sharpe ratio, but only the months below $L$ count as risk: a fund volatile upward is not penalized.
**To change it** $L$: `MAR_YR`.

### Calmar ratio
**Formula** $\dfrac{R_{ann}}{|\text{MDD}|}$ · **Excel** `=R_ann/ABS(MDD)`
**What it says** the yearly return per unit of worst fall.
**To change it** the window: the period above (practitioners often take 3 years).

### Omega ratio
**Formula** $\Omega = \dfrac{\sum_t \max(r_t - L, 0)}{\sum_t \max(L - r_t, 0)}$ · **Excel** `=SUMPRODUCT((r>L)*(r-L))/SUMPRODUCT((r<L)*(L-r))`
**What it says** the gains above $L$ against the losses below it, from the whole distribution, skewness and tails included: above 1 = more gained than lost.
**To change it** $L$: `MAR_YR`.

### Stutzer index (ann.)
**Formula** $\operatorname{sign}(\bar{x})\,\sqrt{2\,\max_\theta\left[-\ln \overline{e^{-\theta x}}\right]}\;\sqrt{m}$, with $x = r - r_f$ · **Excel** Solver: maximize `=-LN(AVERAGE(EXP(-theta*x)))` by changing `theta`, then `=SQRT(2*max)*SQRT(12)`
**What it says** the Sharpe ratio when returns are normal, and lower when large losses are more frequent (negative skewness, fat tails): a Sharpe ratio that sees the whole distribution.
**To change it** per month: drop $\sqrt{m}$.

## Against the index
### Beta vs index
**Formula** $\beta = \dfrac{\operatorname{Cov}(r, b)}{\operatorname{Var}(b)}$ · **Excel** `=COVARIANCE.S(r;b)/VAR.S(b)`
**What it says** the sensitivity to the index (1 = moves like it): the market risk taken.
**To change it** the window: the period above; the index: the data (`bench.csv`).

### Correlation with index
**Formula** $\rho = \operatorname{corr}(r, b)$ · **Excel** `=CORREL(r;b)`
**What it says** 1 = always in step; $\rho^2$ is the share of the variance that the index explains.

### Jensen's alpha (ann.)
**Formula** $\alpha = m\left[\overline{r - r_f} - \beta\,\overline{b - r_f}\right]$ · **Excel** `=(AVERAGE(r-rf)-beta*AVERAGE(b-rf))*12`
**What it says** the return above what the beta explains (CAPM): the out-performance once the market risk is paid for.
**To change it** the frequency: $m$. More factors: the Alpha table of the Performance page (Fama-French).

### Treynor ratio (ann.)
**Formula** $\dfrac{m\,\overline{r - r_f}}{\beta}$ · **Excel** `=AVERAGE(r-rf)*12/beta`
**What it says** the excess return per unit of market risk: for diversified portfolios, where only the beta is rewarded.

### Tracking error
**Formula** $\text{TE} = \operatorname{std}(r - b)\,\sqrt{m}$ · **Excel** `=STDEV.S(r-b)*SQRT(12)`
**What it says** the active risk: how far the portfolio strays from the index. Per month: drop $\sqrt{m}$.
**To change it** over 1, 3 or 5 years: the period above.

### Active return (ann.)
**Formula** $m\,\overline{(r - b)}$ · **Excel** `=AVERAGE(r-b)*12`
**What it says** the average out- or under-performance per year: the top of the information ratio.

### Information ratio
**Formula** $\text{IR} = \dfrac{m\,\overline{(r - b)}}{\text{TE}}$ · **Excel** `=AVERAGE(r-b)/STDEV.S(r-b)*SQRT(12)`
**What it says** the active return per unit of active risk: the manager's efficiency. Per month: divide by $\sqrt{m}$.

### Relative return (geometric)
**Formula** $\dfrac{1 + R_p}{1 + R_b} - 1$ · **Excel** `=(1+R_p)/(1+R_b)-1`
**What it says** how much more each euro grew than in the index, as a rate.

### Cumulative excess vs index
**Formula** $R_p - R_b$, the difference of the cumulative returns · **Excel** `=R_p-R_b`
**What it says** the out-performance in points of return, as in fund factsheets.

### Months above the index
**Formula** $\dfrac{\#\{t : r_t > b_t\}}{N}$ · **Excel** `=SUMPRODUCT(--(r>b))/COUNT(r)`
**What it says** the success ratio against the index: how often the manager beats it.

### Up capture (bull ratio)
**Formula** $\dfrac{\left(\prod_{b_t > 0}(1 + r_t)\right)^{m/N_{up}} - 1}{\left(\prod_{b_t > 0}(1 + b_t)\right)^{m/N_{up}} - 1}$, $N_{up}$ = the months the index rose · **Excel** the same on `FILTER(r;b>0)` and `FILTER(b;b>0)`
**What it says** the share of the index's rises that the portfolio captures, annualized: above 100 % = more than the index in rising months.

### Down capture (bear ratio)
**Formula** the same over the months with $b_t < 0$ · **Excel** the same on `FILTER(r;b<0)` and `FILTER(b;b<0)`
**What it says** the share of the index's falls that the portfolio suffers: below 100 % = it resists better in falling months.

## Distribution
### Skewness
**Formula** $S = \dfrac{\frac{1}{N}\sum_t (r_t - \bar{r})^3}{\sigma^3}$, $\sigma$ with $1/N$ · **Excel** `=SKEW.P(r)` (`SKEW` corrects for small samples)
**What it says** the asymmetry: negative = large losses more frequent than large gains.

### Kurtosis
**Formula** $K = \dfrac{\frac{1}{N}\sum_t (r_t - \bar{r})^4}{\sigma^4}$ · **Excel** `=SUMPRODUCT((r-AVERAGE(r))^4)/COUNT(r)/STDEV.P(r)^4`
**What it says** the weight of the tails: 3 for the normal law; above = more extreme months.

### Excess kurtosis
**Formula** $K - 3$ · **Excel** close to `=KURT(r)`, which corrects for small samples
**What it says** the tails compared with the normal law's: above 0 = fat tails.

### Jarque-Bera
**Formula** $\text{JB} = \dfrac{N}{6}\left(S^2 + \dfrac{(K-3)^2}{4}\right)$ · **Excel** `=N/6*(S^2+(K-3)^2/4)`
**What it says** a test of normality: large when the skewness or the kurtosis differ from the normal law's (0 and 3).

### Jarque-Bera p-value
**Formula** $p = e^{-\text{JB}/2}$, the chi-squared law with 2 degrees of freedom · **Excel** `=CHISQ.DIST.RT(JB;2)`
**What it says** below 5 %: the returns are not normal, so the Sharpe ratio and a normal-law VaR understate the tail risk. With few months the test is weak.

### Hurst exponent
**Formula** $\dfrac{R}{S}(n) \propto n^{H}$: $H$ = the slope of $\ln(R/S)$ against $\ln n$, over windows of $n$ = 4, 8, 16… months · **Excel** `=SLOPE(LN(RS);LN(n))`
**What it says** the memory of the returns: 0.5 = none (a random walk); above = trends persist; below = moves reverse. It needs at least 32 months and stays noisy over a few years.
**To change it** the window sizes: `hurst` in `src/distribution.py`.

## Ex ante
The same measures over the months before the period: what was known when it started (2021-2025 for 2026). Next to the period's own values, they show whether the risk came out as expected.
### Ex ante: volatility
**Formula** the annualized volatility over the `EX_ANTE_MONTHS` (60) months before the period
**To change it** `EX_ANTE_MONTHS` in config.py (36 for 3 years); blank with fewer than 12 months.

### Ex ante: Sharpe ratio
**Formula** the Sharpe ratio over the same months
**To change it** as the ex-ante volatility.

### Ex ante: tracking error
**Formula** the tracking error over the same months: the active risk a risk manager would have expected
**To change it** as the ex-ante volatility.

## Series
### Base 100
**Formula** $I_t = 100\prod_{i=1}^{t}(1 + r_i)$ · **Excel** `=I_prev*(1+r)`, from 100
**What it says** the portfolios' paths on one scale, whatever their starting value.

### Drawdown (historical)
**Formula** $\text{DD}_t = \dfrac{V_t}{\max_{s \le t} V_s} - 1$ · **Excel** `=V/MAX(V_start:V)-1`, copied down
**What it says** the depth, the length and the frequency of the falls.

### Rolling return
**Formula** $R_{t,n} = \prod_{i=t-n+1}^{t}(1 + r_i) - 1$ · **Excel** `=PRODUCT(1+r_last_n)-1`, copied down
**What it says** the return of the last $n$ months, recomputed every month: how steady the performance is.
**To change it** $n$: the choice above the chart (12, 36 or 60 months).
