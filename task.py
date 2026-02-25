## Importing libraries and files
from crewai import Task

from agents import financial_analyst, verifier, investment_advisor, risk_assessor
from tools import read_financial_document

# BUG FIX 1 (Prompt): Tasks told agents to hallucinate, make up URLs, contradict themselves
# FIXED: Clear professional task descriptions with grounded expected outputs

# BUG FIX 2: All tasks had `agent=financial_analyst` even for other specialist roles
# FIXED: Each task assigned to its correct agent

MARKDOWN_INSTRUCTION = (
    "Format your entire response using Markdown:\n"
    "- Use `#` for the main title, `##` for section headers, `###` for sub-sections\n"
    "- Use `**bold**` for key figures, metrics, and important terms\n"
    "- Use `*italic*` for emphasis and notable observations\n"
    "- Use `- ` bullet points for lists\n"
    "- Use `1.` numbered lists for ranked items or sequential steps\n"
    "- Use `> ` blockquotes for key takeaways or verdicts\n"
    "- Use `|` pipe syntax for tables where data is tabular\n"
    "Do NOT use `---` horizontal rules anywhere in your response.\n"
    "Every response must be well-structured, easy to scan, and professionally formatted."
)

## Task 1: Document Verification
verification = Task(
    description=(
        "Verify that the uploaded financial document is a legitimate financial report.\n"
        "Use the read_financial_document tool with the file path provided in context.\n"
        "Check for the presence of standard financial statements: income statement, balance sheet, "
        "cash flow statement, and any accompanying notes or disclosures.\n"
        "Confirm the document's period, reporting entity, and auditor (if present).\n"
        "Flag anything that appears irregular, incomplete, or non-standard.\n\n"
        f"{MARKDOWN_INSTRUCTION}"
    ),
    expected_output=(
        "# Document Verification Report\n\n"
        "## Overview\n"
        "A brief description of the document, reporting entity, and period.\n\n"
        "## Financial Statements Checklist\n"
        "- **Income Statement**: Present / Not Found\n"
        "- **Balance Sheet**: Present / Not Found\n"
        "- **Cash Flow Statement**: Present / Not Found\n"
        "- **Notes & Disclosures**: Present / Not Found\n\n"
        "## Auditor Information\n"
        "Details of auditor if available.\n\n"
        "## Anomalies & Concerns\n"
        "Any irregularities found.\n\n"
        "> **Verdict**: PASS / FAIL — with one-line justification."
    ),
    agent=verifier,
    tools=[read_financial_document],
    async_execution=False,
)

## Task 2: Core Financial Document Analysis
analyze_financial_document = Task(
    description=(
        "Analyze the financial document to address the user's query: {query}\n"
        "Use the read_financial_document tool to read the document carefully.\n"
        "Extract key financial metrics, trends, and insights. "
        "Ground every finding in specific figures from the document.\n"
        "Cover: revenue trends, profitability, margins, debt levels, cash flow, and any "
        "forward-looking statements present in the report.\n\n"
        f"{MARKDOWN_INSTRUCTION}"
    ),
    expected_output=(
        "# Financial Analysis Report\n\n"
        "## Executive Summary\n"
        "3-5 sentence overview of the company's financial position.\n\n"
        "## Key Financial Metrics\n"
        "- **Revenue**: $X (YoY change: +/-X%)\n"
        "- **Net Income**: $X\n"
        "- **Operating Margin**: X%\n"
        "- **EPS**: $X\n"
        "*(and other relevant metrics with exact figures)*\n\n"
        "## Trends & Analysis\n"
        "### Revenue Trends\n"
        "Detailed analysis with figures.\n\n"
        "### Profitability\n"
        "Detailed analysis with figures.\n\n"
        "### Cash Flow\n"
        "Detailed analysis with figures.\n\n"
        "## Strengths\n"
        "- **Strength 1**: explanation\n\n"
        "## Concerns\n"
        "- **Concern 1**: explanation\n\n"
        "> **Analyst Assessment**: Overall one-paragraph verdict on the company's financial health."
    ),
    agent=financial_analyst,
    tools=[read_financial_document],
    async_execution=False,
)

## Task 3: Investment Analysis
investment_analysis = Task(
    description=(
        "Based on the financial document analysis, provide investment insights relevant to: {query}\n"
        "Use only data found in the financial document and publicly available market context.\n"
        "Assess the company's valuation signals, growth trajectory, competitive positioning, "
        "and capital allocation strategy as evidenced by the financials.\n"
        "All recommendations must be grounded in documented financial facts, not speculation.\n\n"
        f"{MARKDOWN_INSTRUCTION}"
    ),
    expected_output=(
        "# Investment Analysis\n\n"
        "## Investment Thesis\n"
        "> **Stance**: Bullish / Bearish / Neutral\n\n"
        "*One paragraph summary of the thesis.*\n\n"
        "## Key Financial Drivers\n"
        "- **Driver 1**: explanation with figures\n"
        "- **Driver 2**: explanation with figures\n\n"
        "## Valuation Considerations\n"
        "Analysis of valuation based on reported metrics.\n\n"
        "## Growth Catalysts\n"
        "1. Catalyst one\n"
        "2. Catalyst two\n\n"
        "## Key Concerns\n"
        "1. Concern one\n"
        "2. Concern two\n\n"
        "## Suitable Investor Profile\n"
        "Description of who this investment suits.\n\n"
        "*⚠️ Disclaimer: This is not personalized financial advice. Consult a licensed advisor before investing.*"
    ),
    agent=investment_advisor,
    tools=[read_financial_document],
    async_execution=False,
)

## Task 4: Risk Assessment
risk_assessment = Task(
    description=(
        "Conduct a thorough risk assessment based on the financial document for query: {query}\n"
        "Identify risks explicitly disclosed in the document (e.g., risk factors section) "
        "as well as risks implied by the financial data (e.g., high leverage, declining margins, "
        "negative cash flow, customer concentration).\n"
        "Assess each risk by likelihood and potential impact using standard frameworks.\n\n"
        f"{MARKDOWN_INSTRUCTION}"
    ),
    expected_output=(
        "# Risk Assessment Report\n\n"
        "## Risk Summary\n\n"
        "| Risk | Category | Likelihood | Impact |\n"
        "|------|----------|------------|--------|\n"
        "| Risk 1 | Market | High | High |\n"
        "| Risk 2 | Operational | Medium | Medium |\n\n"
        "## Top Risks — Detailed Analysis\n\n"
        "### 1. [Risk Name]\n"
        "**Category**: Market / Credit / Liquidity / Operational\n\n"
        "**Analysis**: Detailed explanation with supporting figures from the document.\n\n"
        "**Mitigation**: Suggested mitigation strategy.\n\n"
        "### 2. [Risk Name]\n"
        "*(same structure)*\n\n"
        "### 3. [Risk Name]\n"
        "*(same structure)*\n\n"
        "## Financial Health Indicators\n"
        "- **Debt-to-Equity**: X\n"
        "- **Current Ratio**: X\n"
        "- **Interest Coverage**: X\n\n"
        "## Macro & Industry Risks\n"
        "Systemic risks relevant to the company's sector.\n\n"
        "> **Overall Risk Rating**: 🟢 Low / 🟡 Moderate / 🔴 High / 🔴🔴 Very High\n\n"
        "> **Justification**: One paragraph explaining the rating."
    ),
    agent=risk_assessor,
    tools=[read_financial_document],
    async_execution=False,
)