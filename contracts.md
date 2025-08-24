# PDF Converter Backend Implementation Contracts

## Overview
This document outlines the backend implementation plan for the PDF Converter Pro application, detailing API contracts, data flows, and integration points with the existing frontend.

## Current Frontend Mock Data (To Replace)

### Mock Functions in `/app/frontend/src/utils/mockData.js`:
- `mockConversionProcess()` - Simulates file conversion
- `mockFileValidation()` - Basic file validation
- `supportedFormats` - File format definitions

### Frontend Integration Points:
- FileConverter component expects: upload, progress, download functionality
- Mock conversion returns: `{ success, originalFile, convertedFileName, fileSize, downloadUrl, conversionTime }`

## API Endpoints to Implement

### 1. File Upload & Conversion Endpoints
```
POST /api/convert/word-to-pdf
POST /api/convert/pdf-to-word
POST /api/convert/txt-to-pdf
POST /api/convert/image-to-pdf
POST /api/convert/excel-to-pdf
```

### 2. File Management Endpoints
```
GET /api/download/{file_id}
DELETE /api/files/{file_id}
GET /api/conversion-status/{job_id}
```

## Backend Libraries & Dependencies

### PDF Processing:
- `reportlab` - PDF generation from text/data
- `PyPDF2` or `pdfplumber` - PDF reading/manipulation
- `pdf2docx` - PDF to Word conversion

### Document Processing:
- `python-docx` - Word document handling
- `openpyxl` - Excel file processing
- `Pillow (PIL)` - Image processing

### File Handling:
- `python-multipart` - File upload support
- `aiofiles` - Async file operations
- `uuid` - Unique file identification

## Implementation Plan

### Phase 1: Core Infrastructure
1. Add required dependencies to requirements.txt
2. Create file upload handlers
3. Implement temporary file storage
4. Add conversion job tracking

### Phase 2: Conversion Engines
1. Word ↔ PDF conversion
2. Text → PDF conversion  
3. Image → PDF conversion
4. Excel → PDF conversion

### Phase 3: API Integration
1. Replace mock functions in frontend
2. Update FileConverter component
3. Implement real progress tracking
4. Add proper error handling

## Data Models

### ConversionJob
```python
{
    "id": "uuid",
    "original_filename": "string",
    "converted_filename": "string", 
    "from_format": "string",
    "to_format": "string",
    "status": "pending|processing|completed|failed",
    "file_size": "int",
    "conversion_time": "float",
    "created_at": "datetime",
    "download_url": "string"
}
```

## Frontend Integration Changes

### Remove from `mockData.js`:
- Replace `mockConversionProcess()` with actual API calls
- Replace `mockFileValidation()` with server-side validation
- Keep `supportedFormats` for client-side reference

### Update `FileConverter.jsx`:
- Replace mock API calls with real endpoints
- Add real-time conversion progress
- Implement actual file download
- Add proper error handling for conversion failures

## File Storage Strategy
- Temporary storage for uploads in `/tmp/conversions/`
- Automatic cleanup after download or timeout
- Unique file naming with UUIDs
- Size limits: 50MB per file

## Security Considerations
- File type validation on server
- Virus scanning for uploads
- Temporary file cleanup
- Rate limiting for API endpoints
- File size restrictions

## Success Criteria
✅ Replace all mock functionality with real conversion  
✅ Support all 5 conversion types: Word↔PDF, Text→PDF, Image→PDF, Excel→PDF  
✅ Maintain existing UI/UX experience  
✅ Add proper error handling and validation  
✅ Implement file download functionality  
✅ Add conversion progress tracking