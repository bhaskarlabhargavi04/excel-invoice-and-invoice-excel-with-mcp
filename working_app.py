from flask import Flask, render_template, request, jsonify, send_file
import os
import json
import subprocess
from datetime import datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)

# Ensure directories exist
os.makedirs('uploads', exist_ok=True)
os.makedirs('outputs', exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/box-files')
def get_box_files():
    try:
        process = subprocess.Popen(
            ['python', 'working_mcp.py'],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        init_req = {"jsonrpc": "2.0", "id": 1, "method": "initialize"}
        process.stdin.write(json.dumps(init_req) + '\n')
        process.stdin.flush()
        process.stdout.readline()
        
        tool_req = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "list_box_files", "arguments": {}}
        }
        
        process.stdin.write(json.dumps(tool_req) + '\n')
        process.stdin.flush()
        
        stdout_output, stderr_output = process.communicate()
        
        lines = stdout_output.strip().split('\n')
        for line in lines:
            if line.strip():
                try:
                    parsed = json.loads(line.strip())
                    if parsed.get('id') == 2:  # Tool call response
                        result = json.loads(parsed['result']['content'][0]['text'])
                        return jsonify(result)
                except Exception as e:
                    continue
        
        return jsonify({'success': False, 'error': f'No valid response. Output: {stdout_output[:200]}'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/process', methods=['POST'])
def process_file():
    try:
        operation = request.form.get('operation')
        source = request.form.get('source', 'local')
        file = request.files.get('file')
        box_file_id = request.form.get('box_file_id')
        
        if source == 'box' and box_file_id:
            # Process Box file
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            if operation == 'excel_to_invoice':
                output_filename = f"box_invoice_{timestamp}.pdf"
            else:
                output_filename = f"box_extracted_{timestamp}.xlsx"
            
            output_path = os.path.join('outputs', output_filename)
            
            process = subprocess.Popen(
                ['python', 'working_mcp.py'],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            init_req = {"jsonrpc": "2.0", "id": 1, "method": "initialize"}
            process.stdin.write(json.dumps(init_req) + '\n')
            process.stdin.flush()
            process.stdout.readline()
            
            tool_req = {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "process_box_file",
                    "arguments": {
                        "file_id": box_file_id,
                        "output_path": output_path,
                        "operation": operation
                    }
                }
            }
            
            process.stdin.write(json.dumps(tool_req) + '\n')
            process.stdin.flush()
            
            stdout_output, stderr_output = process.communicate()
            
            lines = stdout_output.strip().split('\n')
            mcp_response = None
            
            for line in lines:
                if line.strip():
                    try:
                        parsed = json.loads(line.strip())
                        if parsed.get('id') == 2:
                            mcp_response = parsed
                            break
                    except:
                        continue
            
            if mcp_response and 'result' in mcp_response:
                result = json.loads(mcp_response['result']['content'][0]['text'])
                
                if result.get('success'):
                    return jsonify({
                        'success': True,
                        'message': result['message'],
                        'download_url': f'/download/{output_filename}',
                        'mcp_result': result
                    })
                else:
                    return jsonify({'success': False, 'error': result.get('error')})
            
            return jsonify({'success': False, 'error': 'No valid MCP response for Box file'})
        
        if not file:
            return jsonify({'success': False, 'error': 'No file uploaded'})
        
        # Save file with proper extension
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
        
        # Call MCP
        process = subprocess.Popen(
            ['python', 'working_mcp.py'],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Initialize
        init_req = {"jsonrpc": "2.0", "id": 1, "method": "initialize"}
        process.stdin.write(json.dumps(init_req) + '\n')
        process.stdin.flush()
        process.stdout.readline()
        
        # Process
        tool_req = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": operation,
                "arguments": {
                    "file_path": input_path,
                    "output_path": output_path
                }
            }
        }
        
        process.stdin.write(json.dumps(tool_req) + '\n')
        process.stdin.flush()
        
        # Wait for MCP to finish and get all output
        try:
            stdout_output, stderr_output = process.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            process.kill()
            return jsonify({'success': False, 'error': 'MCP server timeout'})
        
        if stderr_output:
            print(f"MCP stderr: {stderr_output}")
        
        # Parse MCP responses from stdout
        lines = stdout_output.strip().split('\n')
        mcp_response = None
        
        # Find the tool response (skip initialization response)
        for line in lines:
            if line.strip():
                try:
                    parsed = json.loads(line.strip())
                    if parsed.get('id') == 2:  # Tool call response
                        mcp_response = parsed
                        break
                except:
                    continue
        
        if mcp_response:
            try:
                if 'error' in mcp_response:
                    return jsonify({'success': False, 'error': mcp_response['error']['message']})
                
                if 'result' in mcp_response and 'content' in mcp_response['result']:
                    result_text = mcp_response['result']['content'][0]['text']
                    result = json.loads(result_text)
                    
                    if result.get('success'):
                        return jsonify({
                            'success': True,
                            'message': result['message'],
                            'download_url': f'/download/{output_filename}',
                            'mcp_result': result
                        })
                    else:
                        return jsonify({'success': False, 'error': result.get('error')})
                else:
                    return jsonify({'success': False, 'error': 'Invalid MCP response format'})
            except Exception as e:
                return jsonify({'success': False, 'error': f'MCP parsing error: {str(e)}'})
        
        return jsonify({'success': False, 'error': f'No valid MCP response. Output: {stdout_output[:300]}'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/download/<filename>')
def download_file(filename):
    return send_file(os.path.join('outputs', filename), as_attachment=True)

if __name__ == '__main__':
    print("Working MCP Server - Local Files Only")
    print("Access: http://localhost:5001")
    app.run(debug=True, port=5001)