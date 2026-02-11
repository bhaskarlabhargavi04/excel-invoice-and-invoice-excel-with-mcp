import subprocess
import json
import os

# Test MCP directly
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
init_response = process.stdout.readline()
print(f"Init response: {init_response}")

# Test with actual PDF file
pdf_file = "uploads/input_20251217_200708.pdf"
if os.path.exists(pdf_file):
    tool_req = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "invoice_to_excel",
            "arguments": {
                "file_path": pdf_file,
                "output_path": "outputs/test_direct.xlsx"
            }
        }
    }
    
    process.stdin.write(json.dumps(tool_req) + '\n')
    process.stdin.flush()
    
    response_line = process.stdout.readline()
    stderr_output = process.stderr.read()
    
    print(f"Response: {response_line}")
    print(f"Stderr: {stderr_output}")
    
    if response_line:
        try:
            response = json.loads(response_line)
            print(f"Parsed response: {response}")
        except Exception as e:
            print(f"JSON parse error: {e}")
else:
    print(f"PDF file not found: {pdf_file}")

process.terminate()