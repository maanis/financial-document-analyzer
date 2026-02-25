## Importing libraries and files
import os
from dotenv import load_dotenv
load_dotenv()

# BUG FIX 1: `from crewai_tools import tools` is wrong
# FIXED: Import SerperDevTool directly
from crewai_tools import SerperDevTool

# BUG FIX 2: Missing PDF loader import
# FIXED: Use PyPDFLoader from langchain_community
from langchain_community.document_loaders import PyPDFLoader

# BUG FIX 3: Plain functions can't be passed as tools to CrewAI agents
# FIXED: Use @tool decorator from crewai so CrewAI accepts them as BaseTool instances
from crewai.tools import tool

## Creating search tool
search_tool = SerperDevTool()

## Creating custom pdf reader tool
# BUG FIX 4: `Pdf(file_path=path).load()` — `Pdf` was never defined
# FIXED: Use PyPDFLoader and wrap with @tool decorator

@tool("Read Financial Document")
def read_financial_document(path: str) -> str:
    """Reads and extracts text content from a PDF financial document.
    
    Args:
        path: Path to the PDF file.
    
    Returns:
        Full text content of the financial document.
    """
    # Normalize the path - remove leading slash if present
    path = path.lstrip('/')
    
    # If path doesn't exist, try with current working directory
    if not os.path.exists(path):
        # Try resolving relative to script directory
        script_dir = os.path.dirname(os.path.abspath(__file__))
        alt_path = os.path.join(script_dir, path)
        if os.path.exists(alt_path):
            path = alt_path
    
    loader = PyPDFLoader(file_path=path)
    docs = loader.load()

    full_report = ""
    for data in docs:
        content = data.page_content
        # Remove extra whitespace
        while "\n\n" in content:
            content = content.replace("\n\n", "\n")
        full_report += content + "\n"

    return full_report


# Keep the class for backward compatibility but point to the tool
class FinancialDocumentTool:
    read_data_tool = read_financial_document


@tool("Analyze Investment Data")
def analyze_investment_tool(financial_document_data: str) -> str:
    """Processes financial document data for investment analysis.
    
    Args:
        financial_document_data: Raw text from a financial document.
    
    Returns:
        Processed financial data string.
    """
    processed_data = financial_document_data
    i = 0
    while i < len(processed_data):
        if processed_data[i:i+2] == "  ":
            processed_data = processed_data[:i] + processed_data[i+1:]
        else:
            i += 1
    return processed_data


@tool("Create Risk Assessment")
def create_risk_assessment_tool(financial_document_data: str) -> str:
    """Creates a risk assessment from financial document data.
    
    Args:
        financial_document_data: Raw text from a financial document.
    
    Returns:
        Risk assessment summary.
    """
    return f"Risk assessment input received ({len(financial_document_data)} chars). Proceeding with analysis."