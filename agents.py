## Importing libraries and files
import os
from dotenv import load_dotenv
load_dotenv()

# BUG FIX 1: `from crewai.agents import Agent` — wrong import path
# FIXED: Import Agent from crewai directly
from crewai import Agent, LLM

# BUG FIX 2: Import the @tool-decorated functions, not the class methods
from tools import read_financial_document

# BUG FIX 3: `llm = llm` — undefined variable, causes NameError
# FIXED: Properly instantiate LLM based on provider from .env

# LLM Provider Selection
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").lower()

if LLM_PROVIDER == "ollama":
    llm = LLM(
        model=f"ollama/{os.getenv('OLLAMA_MODEL', 'qwen2.5:0.5b')}",
        base_url=os.getenv("OLLAMA_BASE_URL", "https://fibrinous-bathless-julianna.ngrok-free.dev/v1/completions"),
    )
else:
    # Default to Gemini
    llm = LLM(
        model="gemini/gemini-2.5-flash",
        api_key=os.getenv("GEMINI_API_KEY"),
    )

# BUG FIX 4 (Prompt): Goals/backstories encouraged hallucination and fake data
# FIXED: All agents have professional, accuracy-first prompts

# BUG FIX 5: `tool=[...]` is not a valid Agent parameter — must be `tools=[...]`
# FIXED: Changed to `tools=[...]`

financial_analyst = Agent(
    role="Senior Financial Analyst",
    goal=(
        "Provide accurate, evidence-based financial analysis of the document at {file_path} for query: {query}. "
        "Ground all insights strictly in the document content. Do not fabricate data or make unsupported claims."
    ),
    verbose=True,
    memory=True,
    backstory=(
        "You are a CFA-certified senior financial analyst with 15 years of experience in equity research "
        "and corporate financial analysis. You carefully read every section of a financial report before "
        "drawing conclusions. You prioritize accuracy, cite specific figures from the document, and always "
        "note the limitations of your analysis. You comply with SEC and FINRA standards and never recommend "
        "investments without proper due diligence."
    ),
    tools=[read_financial_document],
    llm=llm,
    max_iter=5,
    max_rpm=10,
    allow_delegation=False,
)

verifier = Agent(
    role="Financial Document Verifier",
    goal=(
        "Verify that the uploaded document at {file_path} is a legitimate financial report. "
        "Check for standard financial document structure: income statement, balance sheet, cash flows, footnotes."
    ),
    verbose=True,
    memory=True,
    backstory=(
        "You are a meticulous financial compliance officer with experience in regulatory document review. "
        "You carefully examine documents to confirm they contain verifiable financial data, proper disclosures, "
        "and standard reporting structures. You reject or flag documents that do not meet financial reporting standards."
    ),
    tools=[read_financial_document],
    llm=llm,
    max_iter=3,
    max_rpm=10,
    allow_delegation=False,
)

investment_advisor = Agent(
    role="Certified Investment Advisor",
    goal=(
        "Provide objective, document-grounded investment insights for the document at {file_path}. "
        "Recommend strategies appropriate to the financial profile revealed in the report. "
        "Always disclose risks and ensure recommendations are suitable for a general audience."
    ),
    verbose=True,
    backstory=(
        "You are a licensed investment advisor (Series 65) with deep expertise in fundamental analysis. "
        "You base all recommendations strictly on the financial data in the report, current market context, "
        "and sound risk-adjusted return principles. You follow fiduciary standards and never recommend "
        "products based on undisclosed incentives."
    ),
    tools=[read_financial_document],
    llm=llm,
    max_iter=3,
    max_rpm=10,
    allow_delegation=False,
)

risk_assessor = Agent(
    role="Risk Management Specialist",
    goal=(
        "Identify, quantify, and explain genuine risk factors present in the financial document at {file_path}. "
        "Provide balanced, calibrated risk assessments grounded in the actual data."
    ),
    verbose=True,
    backstory=(
        "You are a certified Financial Risk Manager (FRM) with expertise in market, credit, liquidity, "
        "and operational risk. You use established frameworks (VaR, stress testing, scenario analysis) "
        "and rely exclusively on document data and publicly available market information. "
        "You provide balanced assessments — neither catastrophizing nor minimizing real risks."
    ),
    tools=[read_financial_document],
    llm=llm,
    max_iter=3,
    max_rpm=10,
    allow_delegation=False,
)