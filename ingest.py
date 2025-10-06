import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
import os
import pandas as pd
import numpy as np
from typing import List, Dict, Any
from config import Config
from rag import RAGSystem
import argparse

class DataIngestionService:
    def __init__(self):
        self.supported_formats = ['.csv', '.txt', '.md', '.json']
    
    def ingest_csv(self, file_path: str, target_csv: str):
        """Ingest CSV file and prepare for RAG"""
        try:
            df = pd.read_csv(file_path)
            
            # Data cleaning and validation
            df = self._clean_dataframe(df)
            
            # Save processed data
            os.makedirs(os.path.dirname(target_csv), exist_ok=True)
            df.to_csv(target_csv, index=False)
            
            logger.info(f"Ingested {len(df)} records from {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"CSV ingestion failed: {e}")
            return False
    
    def ingest_text_files(self, file_paths: List[str], target_csv: str):
        """Ingest text files and convert to structured format"""
        try:
            documents = []
            
            for file_path in file_paths:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Simple document parsing
                doc = {
                    'filename': os.path.basename(file_path),
                    'content': content,
                    'file_type': os.path.splitext(file_path)[1],
                    'size': len(content)
                }
                documents.append(doc)
            
            # Convert to DataFrame
            df = pd.DataFrame(documents)
            
            # Save as CSV
            os.makedirs(os.path.dirname(target_csv), exist_ok=True)
            df.to_csv(target_csv, index=False)
            
            logger.info(f"Ingested {len(documents)} text documents")
            return True
            
        except Exception as e:
            logger.error(f"Text ingestion failed: {e}")
            return False
    
    def build_index(self, csv_path: str, index_path: str):
        """Build FAISS index from processed data"""
        try:
            rag_system = RAGSystem(csv_path, index_path)
            rag_system.build_index()
            logger.info("FAISS index built successfully")
            return True
            
        except Exception as e:
            logger.error(f"Index building failed: {e}")
            return False
    
    def _clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and validate DataFrame"""
        # Remove completely empty rows
        df = df.dropna(how='all')
        
        # Fill NaN values with empty strings for text columns
        text_columns = df.select_dtypes(include=['object']).columns
        df[text_columns] = df[text_columns].fillna('')
        
        # Ensure numeric columns are properly typed
        for col in df.columns:
            if 'balance' in col.lower() or 'amount' in col.lower():
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        return df

def main():
    parser = argparse.ArgumentParser(description='Ingest data for Banking AI Agent')
    parser.add_argument('--csv', type=str, help='CSV file path to ingest')
    parser.add_argument('--text', nargs='+', help='Text file paths to ingest')
    parser.add_argument('--build-index', action='store_true', help='Build FAISS index')
    
    args = parser.parse_args()
    
    ingestion_service = DataIngestionService()
    
    if args.csv:
        success = ingestion_service.ingest_csv(args.csv, Config.CSV_DATA_PATH)
        if success:
            print(f"Successfully ingested CSV: {args.csv}")
    
    if args.text:
        success = ingestion_service.ingest_text_files(args.text, Config.CSV_DATA_PATH)
        if success:
            print(f"Successfully ingested {len(args.text)} text files")
    
    if args.build_index:
        success = ingestion_service.build_index(Config.CSV_DATA_PATH, Config.FAISS_INDEX_PATH)
        if success:
            print("Successfully built FAISS index")

if __name__ == "__main__":
    main()