"""Every page of the web app runs on the fake data without an error."""
from streamlit.testing.v1 import AppTest


def test_every_page_runs() -> None:
    """Run the app, then switch to each page and check that nothing raised."""
    app = AppTest.from_file("../app.py", default_timeout=180).run()
    assert not app.exception
    for page in ["app_pages/portfolio.py", "app_pages/performance.py", "app_pages/risk.py"]:
        app.switch_page(page).run()
        assert not app.exception, page
        assert app.title[0].value in ("Portfolio", "Performance", "Risk")
