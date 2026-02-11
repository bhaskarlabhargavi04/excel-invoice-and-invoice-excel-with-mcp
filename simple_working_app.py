from flask import Flask, render_template, request, jsonify, send_file
import os
import json
import subprocess
from datetime import datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)

os.makedirs('uploads', exist_ok=True)
os.makedirs('outputs', exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process_file():
    try:
        operation = request.form.get('operation')
        file = request.files.get('file')
        
        if not file:
            return jsonify({'success': False, 'error': 'No file uploaded'})
        
        # Save file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        original_ext = os.path.splitext(file.filename)[1].lower()
        filename = f"input_{timestamp}{original_ext}"
        input_path = os.path.join('uploads', filename)
        file.save(input_path)
        
        # Output file
        if operation == 'excel_to_invoice':
            output_filename = f"invoice_{timestamp}.pdf"
        else:
            output_filename = f"extracted_{timestamp}.xlsx"
        
        output_path = os.path.join('outputs', output_filename)
        
        # Call MCP with simpler approach
        cmd = f'echo {{"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {{"name": "{operation}", "arguments": {{"file_path": "{input_path}", "output_path": "{output_path}"}}}}}} | python working_mcp.py'
        
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.stdout:
            lines = result.stdout.strip().split('\n')
            # Get the last line which should be the JSON response
            for line in reversed(lines):
                if line.strip().startswith('{"jsonrpc"'):
                    try:
                        response = json.loads(line.strip())
                        if 'result' in response:
                            mcp_result = json.loads(response['result']['content'][0]['text'])
                            
                            if mcp_result.get('success'):
                                return jsonify({
                                    'success': True,
                                    'message': mcp_result['message'],
                                    'download_url': f'/download/{output_filename}',
                                    'mcp_result': mcp_result
                                })
                            else:
                                return jsonify({'success': False, 'error': mcp_result.get('error', 'Unknown error')})
                    except Exception as e:
                        continue
        
        return jsonify({'success': False, 'error': f'MCP processing failed. Output: {result.stdout[:200]}'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/download/<filename>')
def download_file(filename):
    return send_file(os.path.join('outputs', filename), as_attachment=True)

if __name__ == '__main__':
    print("Simple Working MCP Server")
    print("Access: http://localhost:5002")
    app.run(debug=True, port=5002)