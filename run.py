import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

"""
Banking AI Agent - Main Runner Script

This script provides different ways to run the Banking AI Agent:
1. Command-line interface for testing
2. Streamlit web interface
3. FastAPI REST API server

Usage:
    python run.py --mode cli          # Command-line interface
    python run.py --mode streamlit    # Web interface
    python run.py --mode api          # REST API server
    python run.py --mode ingest --csv sample_data.csv  # Data ingestion
"""

import argparse
import sys
import os
from pathlib import Path

# Add current directory to path for imports
sys.path.append(str(Path(__file__).parent))

def run_cli():
    """Run command-line interface"""
    from app import BankingAIAgent
    import json
    
    print("🏦 Banking AI Agent - Command Line Interface")
    print("=" * 50)
    
    # Initialize agent
    try:
        agent = BankingAIAgent()
        print("✅ Agent initialized successfully\n")
    except Exception as e:
        print(f"❌ Agent initialization failed: {e}")
        return
    
    print("Enter 'quit' to exit, 'help' for commands")
    
    while True:
        try:
            query = input("\n🤔 Your query: ").strip()
            
            if query.lower() == 'quit':
                print("👋 Goodbye!")
                break
            elif query.lower() == 'help':
                print("\nAvailable commands:")
                print("  help     - Show this help")
                print("  quit     - Exit the program")
                print("  history  - Show query history")
                print("  debug    - Toggle debug mode")
                print("\nExample queries:")
                print("  What is the sum of balances for Siya Salvi and Anya Chana?")
                print("  Show me the balance of John Doe")
                print("  What is the average balance of all customers?")
                continue
            elif query.lower() == 'history':
                history = agent.get_query_history("cli_session", limit=5)
                print("\n📜 Recent queries:")
                for i, h in enumerate(history, 1):
                    print(f"  {i}. {h.get('query', '')[:50]}...")
                continue
            
            if not query:
                continue
            
            print("\n🤖 Processing...")
            result = agent.process_query(query, "cli_session")
            
            print(f"\n📝 Intent: {result.get('intent')}")
            print(f"💬 Response: {result.get('final_response')}")
            print(f"⏱️  Time: {result.get('execution_time_ms', 0):.2f}ms")
            
            # Show debug info if requested
            if result.get('intent') != 'semantic':
                show_debug = input("\n🔍 Show debug details? (y/n): ").strip().lower()
                if show_debug == 'y':
                    print("\n🔧 Execution Details:")
                    print(json.dumps(result.get('execution_details', {}), indent=2))
        
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")

def run_streamlit():
    """Run Streamlit web interface"""
    import subprocess
    import sys
    
    print("🌐 Starting Streamlit web interface...")
    try:
        subprocess.run([sys.executable, "-m", "streamlit", "run", "ui_streamlit.py"])
    except KeyboardInterrupt:
        print("\n👋 Streamlit server stopped")

def run_api():
    """Run FastAPI REST API server"""
    from api import main
    print("🚀 Starting FastAPI REST API server...")
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 API server stopped")

def run_ingest(csv_path=None, text_files=None, build_index=False):
    """Run data ingestion"""
    from ingest import DataIngestionService
    
    print("📥 Starting data ingestion...")
    
    service = DataIngestionService()
    
    if csv_path:
        print(f"Processing CSV: {csv_path}")
        success = service.ingest_csv(csv_path, "data/customer_data.csv")
        if success:
            print("✅ CSV ingestion completed")
        else:
            print("❌ CSV ingestion failed")
    
    if text_files:
        print(f"Processing text files: {text_files}")
        success = service.ingest_text_files(text_files, "data/text_data.csv")
        if success:
            print("✅ Text ingestion completed")
        else:
            print("❌ Text ingestion failed")
    
    if build_index:
        print("Building FAISS index...")
        success = service.build_index("data/customer_data.csv", "data/faiss_index")
        if success:
            print("✅ Index building completed")
        else:
            print("❌ Index building failed")

def setup_directories():
    """Create necessary directories"""
    directories = ["data", "logs", "cache"]
    for directory in directories:
        os.makedirs(directory, exist_ok=True)

def main():
    parser = argparse.ArgumentParser(description="Banking AI Agent Runner")
    parser.add_argument(
        "--mode",
        choices=["cli", "streamlit", "api", "ingest"],
        default="cli",
        help="Run mode (default: cli)"
    )
    parser.add_argument("--csv", help="CSV file for ingestion")
    parser.add_argument("--text", nargs="+", help="Text files for ingestion")
    parser.add_argument("--build-index", action="store_true", help="Build FAISS index")
    
    args = parser.parse_args()
    
    # Setup directories
    setup_directories()
    
    # Run based on mode
    if args.mode == "cli":
        run_cli()
    elif args.mode == "streamlit":
        run_streamlit()
    elif args.mode == "api":
        run_api()
    elif args.mode == "ingest":
        run_ingest(args.csv, args.text, args.build_index)

if __name__ == "__main__":
    main()
