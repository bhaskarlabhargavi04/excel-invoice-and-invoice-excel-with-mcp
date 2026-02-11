# 🚀 MCP Excel-Invoice Processor

A beautiful web application that processes Excel and Invoice files using **MCP (Model Context Protocol)** with **Gemini AI**.

## ✨ Features

- **📊 Excel → Invoice**: Convert Excel/CSV files to professional Invoice PDFs
- **📄 Invoice → Excel**: Extract data from Invoice files to structured Excel reports
- **🔗 MCP Integration**: Uses Model Context Protocol for standardized AI tool communication
- **🤖 Gemini AI**: Powered by Google's Gemini 2.0 Flash model
- **🎨 Beautiful UI**: Modern, responsive web interface
- **📱 Mobile Friendly**: Works on desktop and mobile devices

## 🛠️ Setup Instructions

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure API Key
Edit `.env` file with your Gemini API key:
```
GEMINI_API_KEY=your_gemini_api_key_here
```

### 3. Run the Application
```bash
python app.py
```

### 4. Access the Web Interface
Open your browser and go to: **http://localhost:5000**

## 🎯 How to Use

### Excel to Invoice
1. Select "Excel to Invoice" operation
2. Upload your Excel (.xlsx, .xls) or CSV file
3. Click "Process via MCP Server"
4. Download the generated Invoice PDF

### Invoice to Excel
1. Select "Invoice to Excel" operation
2. Upload your Invoice file (.pdf, .png, .jpg, .jpeg)
3. Click "Process via MCP Server"
4. Download the extracted Excel report

## 🏗️ Architecture

```
Web Interface → Flask App → MCP Client → MCP Server → Gemini AI → Results
```

### MCP Protocol Flow
1. **Web Interface** sends file and operation type
2. **Flask App** starts MCP client and server communication
3. **MCP Server** processes the file using appropriate tools
4. **Gemini AI** performs the actual conversion/extraction
5. **Results** are returned through the MCP protocol chain

## 📁 Project Structure

```
excel-invoice and vice versa/
├── app.py                 # Flask web application
├── mcp_server.py          # MCP server with Gemini integration
├── templates/
│   └── index.html         # Beautiful web interface
├── uploads/               # Temporary file uploads
├── outputs/               # Generated files
├── requirements.txt       # Python dependencies
├── .env                   # API configuration
└── README.md             # This file
```

## 🔧 Technical Details

### MCP Tools Available
- **excel_to_invoice**: Converts Excel/CSV data to Invoice PDF
- **invoice_to_excel**: Extracts Invoice data to Excel format

### Supported File Formats
- **Input**: .xlsx, .xls, .csv, .pdf, .png, .jpg, .jpeg
- **Output**: .pdf (invoices), .xlsx (Excel reports)

### AI Processing
- Uses Gemini 2.0 Flash for intelligent data processing
- Structured prompts for consistent output formatting
- Error handling with fallback data structures

## 🚀 Features in Detail

### Beautiful Web Interface
- Modern gradient design
- Drag & drop file upload
- Real-time processing status
- Mobile responsive layout
- Interactive operation selection

### MCP Integration
- Standardized protocol communication
- JSON-RPC 2.0 messaging
- Tool-based architecture
- Error handling and recovery

### Smart Processing
- Automatic file type detection
- Intelligent data extraction
- Professional invoice formatting
- Multi-sheet Excel reports

## 🎉 Ready to Use!

Your MCP Excel-Invoice Processor is now ready! Simply run `python app.py` and start processing your files through the beautiful web interface with full MCP protocol integration.