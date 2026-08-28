"""
Verification script for Weather Agent setup
Checks if all components are configured correctly
"""

import os
import sys
from pathlib import Path

import anyio
import httpx

from weather_agent.config import MCP_SERVER_URL, MCP_TIMEOUT


def check_environment():
    """Check if .env file exists and is configured"""
    print("🔍 Checking environment configuration...")

    env_file = Path(".env")
    if not env_file.exists():
        print("❌ .env file not found")
        print("   Run: echo 'GOOGLE_API_KEY=your_key' > .env")
        return False

    # Check if GOOGLE_API_KEY is set
    from dotenv import load_dotenv

    _ = load_dotenv()

    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key or api_key == "your_google_api_key_here":
        print("❌ GOOGLE_API_KEY not configured in .env")
        print("   Get key from: https://aistudio.google.com/apikey")
        return False

    print(f"✅ GOOGLE_API_KEY configured ({api_key[:10]}...)")
    return True


def check_dependencies():
    """Check if required packages are installed"""
    print("\n🔍 Checking dependencies...")

    required_packages = [
        ("google.adk", "Google ADK"),
        ("google.generativeai", "Google Generative AI"),
        ("mcp", "MCP"),
        ("fastmcp", "FastMCP"),
        ("dotenv", "python-dotenv"),
        ("httpx", "httpx"),
    ]

    all_installed = True
    for package, name in required_packages:
        try:
            __import__(package)
            print(f"✅ {name}")
        except ImportError:
            print(f"❌ {name} not installed")
            all_installed = False

    if not all_installed:
        print("\n   Install with: uv sync")
        print(
            "   Or: pip install google-adk google-generativeai mcp fastmcp python-dotenv httpx"
        )

    return all_installed


def check_agent_structure():
    """Check if agent directory structure is correct"""
    print("\n🔍 Checking agent structure...")

    required_files = [
        "weather_agent/agent.py",
        "weather_agent/__init__.py",
    ]

    all_exist = True
    for file_path in required_files:
        path = Path(file_path)
        if path.exists():
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path} not found")
            all_exist = False

    return all_exist


def check_mcp_server():
    """Check if MCP server is accessible"""
    print("\n🔍 Checking MCP server connectivity...")

    server_url = MCP_SERVER_URL

    try:

        async def test_connection():
            async with httpx.AsyncClient(timeout=MCP_TIMEOUT) as client:
                response = await client.get(server_url)
                return response.status_code

        status_code = anyio.run(test_connection)

        if status_code in [200, 404]:  # 404 is expected for GET on MCP endpoint
            print(f"✅ MCP server reachable at {server_url}")
            return True
        else:
            print(f"⚠️  MCP server returned status {status_code}")
            return False

    except httpx.RequestError as error:
        print(f"❌ Cannot reach MCP server: {error}")
        return False


def check_agent_import():
    """Try to import the agent"""
    print("\n🔍 Checking agent import...")

    try:
        # Suppress warnings during import
        import warnings

        warnings.filterwarnings("ignore")

        from weather_agent import root_agent

        print(f"✅ Agent imported successfully: {root_agent.name}")
        print(f"   Model: {root_agent.model}")
        return True
    except (ImportError, AttributeError, RuntimeError) as error:
        print(f"❌ Failed to import agent: {error}")
        return False


def main():
    """Run all verification checks"""
    print("=" * 60)
    print("Weather Agent Setup Verification")
    print("=" * 60)
    print()

    checks = [
        check_environment(),
        check_dependencies(),
        check_agent_structure(),
        check_mcp_server(),
        check_agent_import(),
    ]

    print("\n" + "=" * 60)
    if all(checks):
        print("✅ All checks passed!")
        print("\n🚀 Ready to start!")
        print("   Run: uv run adk web")
        print("\n📍 Then open: http://localhost:8000")
        return 0
    else:
        print("❌ Some checks failed")
        print("\n⚠️  Fix the issues above and run this script again")
        return 1


if __name__ == "__main__":
    sys.exit(main())
