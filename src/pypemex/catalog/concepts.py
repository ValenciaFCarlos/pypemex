"""Initial catalog: the EDGAR (SEC XBRL companyfacts) concepts.

Source labels are kept exactly as the source publishes them. No sums are
chosen here: a concept maps to one source label, nothing more.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd

SOURCE_EDGAR = "SEC EDGAR XBRL companyfacts (CIK 932782)"


@dataclass(frozen=True)
class Concept:
    canonical_name: str
    source_label: str
    source: str
    note: str = ""


CONCEPTS = (
    Concept("revenue", "Revenue", SOURCE_EDGAR),
    Concept("gross_profit", "GrossProfit", SOURCE_EDGAR),
    Concept("operating_profit_loss", "ProfitLossFromOperatingActivities", SOURCE_EDGAR),
    Concept("net_profit_loss", "ProfitLoss", SOURCE_EDGAR),
    Concept(
        "depreciation_and_amortisation_expense",
        "DepreciationAndAmortisationExpense",
        SOURCE_EDGAR,
    ),
    Concept("administrative_expense", "AdministrativeExpense", SOURCE_EDGAR),
    Concept("finance_costs", "FinanceCosts", SOURCE_EDGAR),
    Concept(
        "operating_cash_flow",
        "CashFlowsFromUsedInOperatingActivities",
        SOURCE_EDGAR,
        "operating activities",
    ),
    Concept(
        "investing_cash_flow",
        "CashFlowsFromUsedInInvestingActivities",
        SOURCE_EDGAR,
        "investing activities",
    ),
    Concept(
        "financing_cash_flow",
        "CashFlowsFromUsedInFinancingActivities",
        SOURCE_EDGAR,
        "financing activities",
    ),
    Concept("cash_and_cash_equivalents", "CashAndCashEquivalents", SOURCE_EDGAR),
    Concept("current_assets", "CurrentAssets", SOURCE_EDGAR),
    Concept("current_liabilities", "CurrentLiabilities", SOURCE_EDGAR),
    Concept("equity", "Equity", SOURCE_EDGAR),
    Concept(
        "borrowings",
        "Borrowings",
        SOURCE_EDGAR,
        "excluded from the Power BI model; kept here because the source publishes it",
    ),
    Concept(
        "short_term_borrowings",
        "ShorttermBorrowings",
        SOURCE_EDGAR,
        "published separately; no total is defined here",
    ),
    Concept(
        "long_term_borrowings",
        "LongtermBorrowings",
        SOURCE_EDGAR,
        "published separately; no total is defined here",
    ),
    Concept(
        "current_portion_of_long_term_borrowings",
        "CurrentPortionOfLongtermBorrowings",
        SOURCE_EDGAR,
        "published separately; no total is defined here",
    ),
)

# All EDGAR concepts of the catalog come from this taxonomy.
SOURCE_TAXONOMY = "ifrs-full"


def load_catalog() -> pd.DataFrame:
    """Return the catalog as a DataFrame, one row per concept."""
    return pd.DataFrame([asdict(c) for c in CONCEPTS])


def get_concept(canonical_name: str) -> Concept:
    """Look a concept up by canonical name; raise KeyError if unknown."""
    for concept in CONCEPTS:
        if concept.canonical_name == canonical_name:
            return concept
    raise KeyError(canonical_name)
