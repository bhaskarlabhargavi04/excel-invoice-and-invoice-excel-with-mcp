#!/usr/bin/env python3
"""
Flask Web Application for MCP Excel-Invoice Processing
Beautiful web interface with MCP server integration
"""

from flask import Flask, render_template, request, jsonify, send_file
import os
import json
import subprocess
import threading
import time
from datetime import datetime
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

# Create directories
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

class MCPClient:
    def __init__(self):
        self.mcp_process = None
        self.processing_status = {"status": "idle", "message": "Ready"}
    
    def start_mcp_server(self):
        """Start MCP server process"""
        if self.mcp_process is None:
            self.mcp_process = subprocess.Popen(
                ['python', 'mcp_server.py'],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=0
            )
            
            # Initialize MCP connection
            init_request = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {}
            }
            
            self.mcp_process.stdin.write(json.dumps(init_request) + '\n')
            self.mcp_process.stdin.flush()
            
            # Read response
            response = self.mcp_process.stdout.readline()
            return json.loads(response) if response else None
    
    def call_mcp_tool(self, tool_name, arguments):
        """Call MCP tool"""
        try:
            if not self.mcp_process:
                self.start_mcp_server()
            
            request = {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": arguments
                }
            }
            
            self.mcp_process.stdin.write(json.dumps(request) + '\n')
            self.mcp_process.stdin.flush()
            
            response = self.mcp_process.stdout.readline()
            if response:
                result = json.loads(response)
                if 'result' in result:
                    return json.loads(result['result']['content'][0]['text'])
                else:
                    return {"success": False, "error": result.get('error', {}).get('message', 'Unknown error')}
            
            return {"success": False, "error": "No response from MCP server"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def cleanup(self):
        """Cleanup MCP process"""
        if self.mcp_process:
            self.mcp_process.terminate()
            self.mcp_process = None

# Initialize MCP client
mcp_client = MCPClient()

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/box-files')
def get_box_files():
    """Get list of files from Box"""
    try:
        result = mcp_client.call_mcp_tool('list_box_files', {})
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/process', methods=['POST'])
def process_file():
    """Process file through MCP server"""
    try:
        # Get form data
        operation = request.form.get('operation')
        source = request.form.get('source', 'local')
        file = request.files.get('file')
        box_file_id = request.form.get('box_file_id')
        
        if source == 'box' and box_file_id:
            # Process Box file
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            if operation == 'excel_to_invoice':
                output_filename = f"box_invoice_{timestamp}.pdf"
                tool_name = 'process_box_file_to_invoice'
            else:
                output_filename = f"box_extracted_{timestamp}.xlsx"
                tool_name = 'process_box_file_to_excel'
            
            output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
            
            # Update status
            mcp_client.processing_status = {"status": "processing", "message": f"Processing Box file via MCP..."}
            
            # Call MCP tool
            result = mcp_client.call_mcp_tool(tool_name, {
                "file_id": box_file_id,
                "output_path": output_path
            })
            
            if result.get('success'):
                mcp_client.processing_status = {"status": "completed", "message": "Box file processed successfully"}
                return jsonify({
                    'success': True,
                    'message': result.get('message', 'Processing completed'),
                    'download_url': f'/download/{output_filename}',
                    'mcp_result': result
                })
            else:
                mcp_client.processing_status = {"status": "error", "message": result.get('error', 'Processing failed')}
                return jsonify({'success': False, 'error': result.get('error', 'Processing failed')})
        
        if not file or not operation:
            return jsonify({'success': False, 'error': 'Missing file or operation'})
        
        # Save uploaded file with safe filename
        filename = secure_filename(file.filename)
        # Keep only safe characters
        safe_filename = "".join(c for c in filename if c.isalnum() or c in ('.', '_', '-'))
        if not safe_filename:
            safe_filename = f"file_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        input_path = os.path.join(app.config['UPLOAD_FOLDER'], safe_filename)
        file.save(input_path)
        
        # Generate output filename
        base_name = os.path.splitext(safe_filename)[0]
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if operation == 'excel_to_invoice':
            output_filename = f"{base_name}_invoice_{timestamp}.pdf"
            tool_name = 'excel_to_invoice'
        elif operation == 'invoice_to_excel':
            output_filename = f"{base_name}_extracted_{timestamp}.xlsx"
            tool_name = 'invoice_to_excel'
        else:
            return jsonify({'success': False, 'error': 'Invalid operation'})
        
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
        
        # Update status
        mcp_client.processing_status = {"status": "processing", "message": f"Processing {filename} via MCP..."}
        
        # Call MCP tool
        result = mcp_client.call_mcp_tool(tool_name, {
            "file_path": input_path,
            "output_path": output_path
        })
        
        if result.get('success'):
            mcp_client.processing_status = {"status": "completed", "message": "Processing completed successfully"}
            return jsonify({
                'success': True,
                'message': result.get('message', 'Processing completed'),
                'download_url': f'/download/{output_filename}',
                'mcp_result': result
            })
        else:
            mcp_client.processing_status = {"status": "error", "message": result.get('error', 'Processing failed')}
            return jsonify({'success': False, 'error': result.get('error', 'Processing failed')})
    
    except Exception as e:
        mcp_client.processing_status = {"status": "error", "message": str(e)}
        return jsonify({'success': False, 'error': str(e)})

@app.route('/status')
def get_status():
    """Get processing status"""
    return jsonify(mcp_client.processing_status)

@app.route('/download/<filename>')
def download_file(filename):
    """Download processed file"""
    return send_file(os.path.join(app.config['OUTPUT_FOLDER'], filename), as_attachment=True)

@app.teardown_appcontext
def cleanup_mcp(error):
    """Cleanup MCP client on app shutdown"""
    mcp_client.cleanup()

if __name__ == '__main__':
    print("MCP Excel-Invoice Processor")
    print("Excel -> Invoice PDF via MCP + Gemini")
    print("Invoice -> Excel Report via MCP + Gemini")
    print("Access: http://localhost:5000")
    
    try:
        app.run(debug=True, port=5000)
    finally:
        mcp_client.cleanup()