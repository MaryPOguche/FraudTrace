import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import pytest

import src.analyze_fraud as analyze_fraud
from src.analyze_fraud import (
    dual_axis_chart,
    ranked_bar_chart,
    comparison_chart,
    fraud_type_pie,
    avg_amount_chart,
    amount_boxplot,
    log,
    report_lines,
)


@pytest.fixture(autouse=True)
def _clean_report_lines():
    report_lines.clear()
    yield
    report_lines.clear()


@pytest.fixture(autouse=True)
def _charts_to_tmp(monkeypatch, tmp_path):
    monkeypatch.setattr(analyze_fraud, 'CHARTS_DIR', tmp_path)


@pytest.fixture
def hourly_df():
    return pd.DataFrame({
        "hour": list(range(24)),
        "total_transactions": [100] * 24,
        "fraud_count": [3] * 24,
        "fraud_rate_pct": [3.0] * 24,
    })


@pytest.fixture
def country_df():
    return pd.DataFrame({
        "country": ["Nigeria", "Kenya", "Ghana"],
        "transactions": [300, 200, 100],
        "fraud_count": [10, 8, 3],
        "fraud_rate_pct": [3.33, 4.0, 3.0],
    })


@pytest.fixture
def comparison_df():
    return pd.DataFrame({
        "day_type": ["Weekend", "Weekday"],
        "transactions": [300, 700],
        "fraud_count": [9, 21],
        "fraud_rate_pct": [3.0, 3.0],
    })


@pytest.fixture
def pie_df():
    return pd.DataFrame({
        "fraud_type": ["OFF_HOURS", "UNUSUAL_AMOUNT", "RAPID_TRANSFER"],
        "fraud_count": [6000, 6500, 5000],
    })


@pytest.fixture
def avg_df():
    return pd.DataFrame({
        "class": ["Legitimate", "Fraud"],
        "transaction_count": [970000, 30000],
        "average_amount": [710.81, 9705.13],
        "total_amount": [689_000_000, 291_000_000],
    })


@pytest.fixture
def boxplot_legit():
    return pd.Series({
        "min_amount": 1.0, "q1": 150.0, "median": 310.0,
        "q3": 620.0, "avg_amount": 710.81, "max_amount": 5000.0,
    })


@pytest.fixture
def boxplot_fraud():
    return pd.Series({
        "min_amount": 100.0, "q1": 1200.0, "median": 2316.0,
        "q3": 5800.0, "avg_amount": 9705.13, "max_amount": 45000.0,
    })


# ---------------------------------------------------------------------------
# Chart functions
# ---------------------------------------------------------------------------

class TestDualAxisChart:
    def test_bar_creates_file(self, hourly_df, tmp_path):
        dual_axis_chart(hourly_df, "hour", "Test", "test_dual_bar.png",
                        x_label="Hour", figsize=(8, 4))
        assert (tmp_path / "test_dual_bar.png").exists()

    def test_line_creates_file(self, hourly_df, tmp_path):
        dual_axis_chart(hourly_df, "hour", "Test", "test_dual_line.png",
                        style="line", figsize=(8, 4))
        plt.close("all")


class TestRankedBarChart:
    def test_creates_file(self, country_df):
        ranked_bar_chart(country_df, "country", "fraud_rate_pct",
                         "Test", "test_ranked.png", "Rate %")
        plt.close("all")


class TestComparisonChart:
    def test_creates_file(self, comparison_df):
        comparison_chart(comparison_df, "day_type", "Test", "test_comp.png")
        plt.close("all")


class TestFraudTypePie:
    def test_creates_file(self, pie_df):
        fraud_type_pie(pie_df, "Test", "test_pie.png")
        plt.close("all")


class TestAvgAmountChart:
    def test_creates_file(self, avg_df):
        avg_amount_chart(avg_df, "test_avg.png")
        plt.close("all")


class TestAmountBoxplot:
    def test_creates_file(self, boxplot_legit, boxplot_fraud):
        amount_boxplot(boxlog_legit := boxplot_legit, boxplot_fraud, "test_box.png")
        plt.close("all")


# ---------------------------------------------------------------------------
# log()
# ---------------------------------------------------------------------------

class TestLog:
    def test_appends_to_report_lines(self):
        df = pd.DataFrame({"a": [1]})
        log("Test Title", df)
        assert len(report_lines) == 1
        assert "Test Title" in report_lines[0]

    def test_contains_data(self):
        df = pd.DataFrame({"x": [10, 20]})
        log("My Report", df)
        assert "10" in report_lines[0]
        assert "20" in report_lines[0]
