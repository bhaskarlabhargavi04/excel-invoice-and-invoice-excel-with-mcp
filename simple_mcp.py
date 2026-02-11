#!/usr/bin/env python3
import json
import sys
import os
import pandas as pd
import google.generativeai as genai
from datetime import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from dotenv import load_dotenv

load_dotenv()

class SimpleMCP:
    def __init__(self):
        genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
        self.model = genai.GenerativeModel('gemini-2.0-flash')
        
    def excel_to_invoice(self, file_path, output_path):
        try:
            # Read file
            if file_path.lower().endswith('.csv'):
                df = pd.read_csv(file_path)
            else:
                df = pd.read_excel(file_path)
            
            data = df.to_dict('records')[:5]
            
            # Generate with Gemini
            prompt = f"Create invoice from: {json.dumps(data)}"
            response = self.model.generate_content(prompt)
            
            # Create simple PDF
            c = canvas.Canvas(output_path, pagesize=letter)
            c.setFont("Helvetica", 12)
            c.drawString(50, 750, "INVOICE")
            c.drawString(50, 720, f"Generated: {datetime.now().strftime('%Y-%m-%d')}")
            
            y = 680
            for i, row in enumerate(data):
                if y < 100:
                    break
                line = f"Item {i+1}: {str(row)[:60]}"
                c.drawString(50, y, line)
                y -= 20
            
            c.save()
            
            return {"success": True, "message": f"Invoice created: {output_path}"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}

def main():
    mcp = SimpleMCP()
    
    for line in sys.stdin:
        if not line.strip():
            continue
        
        try:
            request = json.loads(line.strip())
            method = request.get('method')
            
            if method == 'initialize':
                response = {
                    "jsonrpc": "2.0",
                    "id": request.get('id'),
                    "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}}
                }
            elif method == 'tools/call':
                params = request.get('params', {})
                args = params.get('arguments', {})
                result = mcp.excel_to_invoice(args['file_path'], args['output_path'])
                response = {
                    "jsonrpc": "2.0",
                    "id": request.get('id'),
                    "result": {"content": [{"type": "text", "text": json.dumps(result)}]}
                }
            else:
                response = {
                    "jsonrpc": "2.0",
                    "id": request.get('id'),
                    "error": {"code": -32601, "message": "Method not found"}
                }
            
            print(json.dumps(response), flush=True)
            
        except Exception as e:
            error_response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": str(e)}
            }
            print(json.dumps(error_response), flush=True)

if __name__ == "__main__":
    main()