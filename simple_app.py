from flask import Flask, render_template, request, jsonify, send_file
import os
import json
import subprocess
from datetime import datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'

os.makedirs('uploads', exist_ok=True)
os.makedirs('outputs', exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process_file():
    try:
        file = request.files.get('file')
        operation = request.form.get('operation')
        
        if not file or operation != 'excel_to_invoice':
            return jsonify({'success': False, 'error': 'Invalid request'})
        
        # Save file
        filename = secure_filename(file.filename)
        input_path = os.path.join('uploads', filename)
        file.save(input_path)
        
        # Output path
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_filename = f"invoice_{timestamp}.pdf"
        output_path = os.path.join('outputs', output_filename)
        
        # Call simple MCP
        process = subprocess.Popen(
            ['python', 'simple_mcp.py'],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Initialize
        init_req = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}
        process.stdin.write(json.dumps(init_req) + '\n')
        process.stdin.flush()
        process.stdout.readline()  # Read init response
        
        # Process
        tool_req = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "excel_to_invoice",
                "arguments": {
                    "file_path": input_path,
                    "output_path": output_path
                }
            }
        }
        
        process.stdin.write(json.dumps(tool_req) + '\n')
        process.stdin.flush()
        
        response_line = process.stdout.readline()
        process.terminate()
        
        if response_line:
            response = json.loads(response_line)
            result = json.loads(response['result']['content'][0]['text'])
            
            if result.get('success'):
                return jsonify({
                    'success': True,
                    'message': result['message'],
                    'download_url': f'/download/{output_filename}'
                })
            else:
                return jsonify({'success': False, 'error': result.get('error', 'Unknown error')})
        
        return jsonify({'success': False, 'error': 'No response from MCP'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/download/<filename>')
def download_file(filename):
    return send_file(os.path.join('outputs', filename), as_attachment=True)

if __name__ == '__main__':
    print("Simple MCP Test Server")
    print("Access: http://localhost:5000")
    app.run(debug=True, port=5000)