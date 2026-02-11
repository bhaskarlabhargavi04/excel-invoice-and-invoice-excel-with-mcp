import json
import sys
import os
import pandas as pd
import google.generativeai as genai
from datetime import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from dotenv import load_dotenv
import requests

load_dotenv()

class WorkingMCP:
    def __init__(self):
        genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
        self.model = genai.GenerativeModel('gemini-2.5-flash')
        
        # Box API setup
        self.box_token = os.getenv('BOX_DEVELOPER_TOKEN')
        self.box_folder_id = os.getenv('BOX_FOLDER_ID')
        self.box_headers = {
            'Authorization': f'Bearer {self.box_token}',
            'Content-Type': 'application/json'
        }
        
    def excel_to_invoice(self, file_path, output_path):
        try:
            # Read data
            if file_path.endswith('.csv'):
                df = pd.read_csv(file_path)
            else:
                df = pd.read_excel(file_path)
            
            # Convert data and handle datetime objects
            df_clean = df.copy()
            for col in df_clean.columns:
                if df_clean[col].dtype == 'datetime64[ns]':
                    df_clean[col] = df_clean[col].dt.strftime('%Y-%m-%d')
            data = df_clean.to_dict('records')
            
            # Generate invoice with Gemini
            row_count = len(data)
            prompt = f"""Create a detailed professional invoice using ALL Excel data. Write ONLY invoice text, no code.
            
            Excel Data: {data}
            
            Format:
            
            ================================
            INVOICE #INV-{datetime.now().strftime('%Y%m%d')}
            Date: {datetime.now().strftime('%Y-%m-%d')}
            ================================
            
            FROM:
            TechCorp Solutions
            123 Business Avenue, Suite 100
            Business City, ST 12345
            Phone: (555) 123-4567
            Email: billing@techcorp.com
            
            BILL TO:
            [List each company with full details]
            
            ================================
            DETAILED SERVICES
            ================================
            
            [For each row, create detailed line items like:]
            
            Item #1 - S1 No: [number]
            Company: [Company Name]
            State: [State] | Type: [Type] | Year: [Year]
            Service Date: [Date]
            Contact: [Contact] | Phone: [Phone No] | Email: [Email]
            Federal Fee: $[Fed] | State Fee: $[state] | AR Fee: $[AR]
            BOIR Status: [BOIR] | EFTPS: [EFTPS]
            Line Total: $[sum of fees]
            
            [Repeat for all rows with ALL column data]
            
            ================================
            SUMMARY
            ================================
            Subtotal: $[total]
            Tax (10%): $[tax amount]
            TOTAL AMOUNT DUE: $[final total]
            
            Payment Terms: Net 30 days
            Thank you for your business!
            
            Use ALL Excel columns and make it comprehensive and professional.
            """
            response = self.model.generate_content(prompt)
            content = response.text
            
            # Create PDF with proper text wrapping
            c = canvas.Canvas(output_path, pagesize=letter)
            width, height = letter
            
            c.setFont("Helvetica-Bold", 16)
            c.drawString(50, height - 50, "INVOICE")
            
            c.setFont("Helvetica", 9)
            y = height - 100
            
            for line in content.split('\n'):
                # Check if we need a new page
                if y < 50:
                    c.showPage()  # Start new page
                    y = height - 50
                    c.setFont("Helvetica", 9)
                
                # Clean and wrap long lines
                clean_line = line.encode('ascii', 'ignore').decode('ascii')
                
                # If line is too long, wrap it
                if len(clean_line) > 85:
                    words = clean_line.split(' ')
                    current_line = ""
                    
                    for word in words:
                        if len(current_line + word) < 85:
                            current_line += word + " "
                        else:
                            if current_line.strip():
                                c.drawString(50, y, current_line.strip())
                                y -= 12
                                # Check for new page in word wrapping
                                if y < 50:
                                    c.showPage()
                                    y = height - 50
                                    c.setFont("Helvetica", 9)
                            current_line = word + " "
                    
                    if current_line.strip():
                        c.drawString(50, y, current_line.strip())
                        y -= 12
                else:
                    c.drawString(50, y, clean_line)
                    y -= 12
            
            c.save()
            return {"success": True, "message": f"Invoice created: {output_path}"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def invoice_to_excel(self, file_path, output_path):
        try:
            # Debug: print the file path being processed
            print(f"Processing file: {file_path}")
            
            # Check if file is supported for invoice processing
            if not file_path.lower().endswith(('.pdf', '.png', '.jpg', '.jpeg')):
                return {"success": False, "error": f"Invoice to Excel only supports PDF, PNG, JPG, JPEG files. Got: {file_path}"}
            
            uploaded_file = genai.upload_file(file_path)
            
            prompt = """Analyze this invoice document and extract ALL data as JSON. Look carefully at the image/PDF content.
            
            Return ONLY valid JSON in this exact format:
            {
                "invoice_number": "[actual invoice number from document]",
                "date": "[actual date from document]",
                "vendor": "[actual company/vendor name from document]",
                "customer": "[customer/bill-to name from document]",
                "total_amount": [actual total amount as number],
                "tax_amount": [actual tax amount as number],
                "subtotal": [actual subtotal as number],
                "line_items": [
                    {
                        "description": "[item description]",
                        "quantity": [quantity as number],
                        "unit_price": [price per unit as number],
                        "total": [line total as number]
                    }
                ]
            }
            
            Extract the ACTUAL data from the document. Do not use placeholder or example data.
            If you cannot read certain fields, use "Not Found" for text fields and 0 for numbers.
            Return ONLY the JSON, no other text."""
            
            response = self.model.generate_content([uploaded_file, prompt])
            
            # Clean the response
            response_text = response.text.strip()
            if response_text.startswith('```json'):
                response_text = response_text[7:-3]
            elif response_text.startswith('```'):
                response_text = response_text[3:-3]
            
            try:
                data = json.loads(response_text)
                # Validate that we got real data, not defaults
                if (data.get('vendor') in ['Test', 'Extracted via MCP + Gemini', 'Not Found'] and 
                    data.get('invoice_number') in ['INV-001', 'Not Found']):
                    print(f"Warning: Gemini may not have extracted real data from {file_path}")
            except Exception as e:
                print(f"JSON parsing failed for {file_path}: {e}")
                print(f"Raw response: {response_text[:500]}")
                # Better fallback with actual file info
                data = {
                    "invoice_number": f"EXTRACTED-{datetime.now().strftime('%Y%m%d')}",
                    "date": datetime.now().strftime('%Y-%m-%d'),
                    "vendor": f"Vendor from {os.path.basename(file_path)}",
                    "customer": "Customer Not Found",
                    "total_amount": 0,
                    "tax_amount": 0,
                    "subtotal": 0,
                    "line_items": [{"description": "Could not extract line items", "quantity": 1, "unit_price": 0, "total": 0}]
                }
            
            # Create comprehensive Excel file
            df_summary = pd.DataFrame([{
                'Invoice Number': data.get('invoice_number', 'Not Found'),
                'Date': data.get('date', 'Not Found'),
                'Vendor': data.get('vendor', 'Not Found'),
                'Customer': data.get('customer', 'Not Found'),
                'Subtotal': data.get('subtotal', 0),
                'Tax Amount': data.get('tax_amount', 0),
                'Total Amount': data.get('total_amount', 0),
                'Source File': os.path.basename(file_path)
            }])
            
            line_items = data.get('line_items', [])
            if line_items:
                df_items = pd.DataFrame(line_items)
            else:
                df_items = pd.DataFrame([{'Note': 'No line items found'}])
            
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                df_summary.to_excel(writer, sheet_name='Invoice Summary', index=False)
                df_items.to_excel(writer, sheet_name='Line Items', index=False)
            
            return {"success": True, "message": f"Excel created: {output_path}"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def list_box_files(self):
        try:
            if not self.box_token:
                return {"success": False, "error": "Box token not configured"}
            
            url = f"https://api.box.com/2.0/folders/{self.box_folder_id}/items"
            response = requests.get(url, headers=self.box_headers)
            
            if response.status_code == 200:
                data = response.json()
                files = []
                
                for item in data.get('entries', []):
                    if item.get('type') == 'file':
                        files.append({
                            'id': item.get('id'),
                            'name': item.get('name'),
                            'size': item.get('size') or 0
                        })
                
                return {"success": True, "files": files}
            else:
                return {"success": False, "error": f"Box API error: {response.status_code}"}
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def process_box_file(self, file_id, output_path, operation):
        try:
            if not self.box_token:
                return {"success": False, "error": "Box token not configured"}
            
            # Get file info first to get the name and extension
            file_info_url = f"https://api.box.com/2.0/files/{file_id}"
            info_response = requests.get(file_info_url, headers=self.box_headers)
            
            if info_response.status_code != 200:
                return {"success": False, "error": f"Failed to get file info: {info_response.status_code}"}
            
            file_info = info_response.json()
            original_name = file_info.get('name', f'file_{file_id}')
            file_ext = os.path.splitext(original_name)[1]
            
            # Download file from Box
            download_url = f"https://api.box.com/2.0/files/{file_id}/content"
            response = requests.get(download_url, headers=self.box_headers)
            
            if response.status_code == 200:
                # Save to temp file with proper extension
                temp_path = f"temp_box_file_{file_id}{file_ext}"
                with open(temp_path, 'wb') as f:
                    f.write(response.content)
                
                # Process based on operation
                if operation == 'excel_to_invoice':
                    result = self.excel_to_invoice(temp_path, output_path)
                else:
                    result = self.invoice_to_excel(temp_path, output_path)
                
                # Cleanup
                try:
                    os.remove(temp_path)
                except:
                    pass
                
                return result
            else:
                return {"success": False, "error": f"Failed to download file: {response.status_code}"}
                
        except Exception as e:
            return {"success": False, "error": str(e)}

def main():
    mcp = WorkingMCP()
    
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
                tool_name = params.get('name')
                args = params.get('arguments', {})
                
                if tool_name == 'excel_to_invoice':
                    result = mcp.excel_to_invoice(args['file_path'], args['output_path'])
                elif tool_name == 'invoice_to_excel':
                    result = mcp.invoice_to_excel(args['file_path'], args['output_path'])
                elif tool_name == 'list_box_files':
                    result = mcp.list_box_files()
                elif tool_name == 'process_box_file':
                    result = mcp.process_box_file(args['file_id'], args['output_path'], args['operation'])
                else:
                    result = {"success": False, "error": "Unknown tool"}
                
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