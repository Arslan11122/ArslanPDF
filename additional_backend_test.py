#!/usr/bin/env python3
"""
Additional Backend API Tests for PDF Converter
Tests Word and Excel conversion endpoints
"""

import requests
import json
import time
import os
import tempfile
from pathlib import Path
from docx import Document
import openpyxl

# Get backend URL from environment
BACKEND_URL = "https://convert-maestro.preview.emergentagent.com/api"

class AdditionalPDFConverterTester:
    def __init__(self):
        self.backend_url = BACKEND_URL
        self.test_results = []
        self.job_ids = []
        
    def log_result(self, test_name, success, message, details=None):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        result = {
            "test": test_name,
            "status": status,
            "message": message,
            "details": details or {}
        }
        self.test_results.append(result)
        print(f"{status}: {test_name} - {message}")
        if details:
            print(f"   Details: {details}")
    
    def create_additional_test_files(self):
        """Create Word and Excel test files"""
        test_files = {}
        
        # Create Word document
        doc = Document()
        doc.add_heading('Test Document', 0)
        doc.add_paragraph('This is a test Word document for PDF conversion.')
        doc.add_heading('Section 1', level=1)
        doc.add_paragraph('This document contains multiple paragraphs and headings.')
        doc.add_paragraph('It will be used to test the Word to PDF conversion functionality.')
        doc.add_heading('Section 2', level=1)
        doc.add_paragraph('The conversion should preserve the document structure and formatting.')
        
        docx_file = tempfile.NamedTemporaryFile(suffix='.docx', delete=False)
        doc.save(docx_file.name)
        docx_file.close()
        test_files['docx'] = docx_file.name
        
        # Create Excel file
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Test Sheet"
        
        # Add headers
        headers = ['Name', 'Age', 'City', 'Score']
        for col, header in enumerate(headers, 1):
            ws.cell(row=1, column=col, value=header)
        
        # Add data
        data = [
            ['John Doe', 30, 'New York', 85],
            ['Jane Smith', 25, 'Los Angeles', 92],
            ['Bob Johnson', 35, 'Chicago', 78],
            ['Alice Brown', 28, 'Houston', 88]
        ]
        
        for row, row_data in enumerate(data, 2):
            for col, value in enumerate(row_data, 1):
                ws.cell(row=row, column=col, value=value)
        
        xlsx_file = tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False)
        wb.save(xlsx_file.name)
        xlsx_file.close()
        test_files['xlsx'] = xlsx_file.name
        
        return test_files
    
    def cleanup_test_files(self, test_files):
        """Clean up temporary test files"""
        for file_path in test_files.values():
            try:
                os.unlink(file_path)
            except:
                pass
    
    def test_word_to_pdf_conversion(self, test_files):
        """Test Word to PDF conversion"""
        try:
            with open(test_files['docx'], 'rb') as f:
                files = {'file': ('test_document.docx', f, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')}
                response = requests.post(f"{self.backend_url}/convert/word-to-pdf", files=files, timeout=30)
            
            if response.status_code != 200:
                self.log_result("Word to PDF - Upload", False, f"Upload failed: {response.status_code}", 
                              {"response": response.text})
                return
            
            data = response.json()
            if not data.get('success') or not data.get('job_id'):
                self.log_result("Word to PDF - Upload", False, "Upload response invalid", data)
                return
            
            job_id = data['job_id']
            self.job_ids.append(job_id)
            self.log_result("Word to PDF - Upload", True, "Word document uploaded successfully", 
                          {"job_id": job_id})
            
            # Check conversion status
            max_attempts = 20
            for attempt in range(max_attempts):
                try:
                    status_response = requests.get(f"{self.backend_url}/convert/status/{job_id}", timeout=10)
                    if status_response.status_code == 200:
                        status_data = status_response.json()
                        status = status_data.get('status')
                        
                        if status == 'completed':
                            self.log_result("Word to PDF - Conversion", True, "Word conversion completed", 
                                          {"conversion_time": status_data.get('conversion_time')})
                            break
                        elif status == 'failed':
                            self.log_result("Word to PDF - Conversion", False, "Word conversion failed", 
                                          {"error": status_data.get('error_message')})
                            break
                        elif status in ['pending', 'processing']:
                            if attempt < max_attempts - 1:
                                time.sleep(3)  # Longer wait for Word conversion
                                continue
                            else:
                                self.log_result("Word to PDF - Conversion", False, "Word conversion timeout")
                        else:
                            self.log_result("Word to PDF - Conversion", False, f"Unknown status: {status}")
                            break
                    else:
                        self.log_result("Word to PDF - Status", False, f"Status check failed: {status_response.status_code}")
                        break
                except Exception as e:
                    if attempt == max_attempts - 1:
                        self.log_result("Word to PDF - Status", False, f"Status error: {str(e)}")
                    else:
                        time.sleep(3)
                        continue
                        
        except Exception as e:
            self.log_result("Word to PDF - Upload", False, f"Upload error: {str(e)}")
    
    def test_excel_to_pdf_conversion(self, test_files):
        """Test Excel to PDF conversion"""
        try:
            with open(test_files['xlsx'], 'rb') as f:
                files = {'file': ('test_spreadsheet.xlsx', f, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
                response = requests.post(f"{self.backend_url}/convert/excel-to-pdf", files=files, timeout=30)
            
            if response.status_code != 200:
                self.log_result("Excel to PDF - Upload", False, f"Upload failed: {response.status_code}", 
                              {"response": response.text})
                return
            
            data = response.json()
            if not data.get('success') or not data.get('job_id'):
                self.log_result("Excel to PDF - Upload", False, "Upload response invalid", data)
                return
            
            job_id = data['job_id']
            self.job_ids.append(job_id)
            self.log_result("Excel to PDF - Upload", True, "Excel file uploaded successfully", 
                          {"job_id": job_id})
            
            # Check conversion status
            max_attempts = 20
            for attempt in range(max_attempts):
                try:
                    status_response = requests.get(f"{self.backend_url}/convert/status/{job_id}", timeout=10)
                    if status_response.status_code == 200:
                        status_data = status_response.json()
                        status = status_data.get('status')
                        
                        if status == 'completed':
                            self.log_result("Excel to PDF - Conversion", True, "Excel conversion completed", 
                                          {"conversion_time": status_data.get('conversion_time')})
                            break
                        elif status == 'failed':
                            self.log_result("Excel to PDF - Conversion", False, "Excel conversion failed", 
                                          {"error": status_data.get('error_message')})
                            break
                        elif status in ['pending', 'processing']:
                            if attempt < max_attempts - 1:
                                time.sleep(3)  # Longer wait for Excel conversion
                                continue
                            else:
                                self.log_result("Excel to PDF - Conversion", False, "Excel conversion timeout")
                        else:
                            self.log_result("Excel to PDF - Conversion", False, f"Unknown status: {status}")
                            break
                    else:
                        self.log_result("Excel to PDF - Status", False, f"Status check failed: {status_response.status_code}")
                        break
                except Exception as e:
                    if attempt == max_attempts - 1:
                        self.log_result("Excel to PDF - Status", False, f"Status error: {str(e)}")
                    else:
                        time.sleep(3)
                        continue
                        
        except Exception as e:
            self.log_result("Excel to PDF - Upload", False, f"Upload error: {str(e)}")
    
    def cleanup_jobs(self):
        """Clean up test jobs"""
        print("\n🧹 Cleaning up test jobs...")
        for job_id in self.job_ids:
            try:
                response = requests.delete(f"{self.backend_url}/convert/cleanup/{job_id}", timeout=10)
                if response.status_code == 200:
                    print(f"   ✅ Cleaned up job {job_id}")
                else:
                    print(f"   ⚠️  Failed to cleanup job {job_id}: {response.status_code}")
            except Exception as e:
                print(f"   ⚠️  Cleanup error for job {job_id}: {str(e)}")
    
    def run_additional_tests(self):
        """Run additional tests for Word and Excel conversion"""
        print("🚀 Starting Additional PDF Converter Tests (Word & Excel)")
        print(f"Backend URL: {self.backend_url}")
        print("=" * 60)
        
        # Create test files
        print("\n📁 Creating additional test files...")
        test_files = self.create_additional_test_files()
        
        try:
            print("\n📄 Testing Word to PDF conversion...")
            self.test_word_to_pdf_conversion(test_files)
            
            print("\n📊 Testing Excel to PDF conversion...")
            self.test_excel_to_pdf_conversion(test_files)
            
        finally:
            # Cleanup
            print("\n🧹 Cleaning up...")
            self.cleanup_test_files(test_files)
            self.cleanup_jobs()
        
        # Print summary
        self.print_summary()
    
    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 60)
        print("📊 ADDITIONAL TEST SUMMARY")
        print("=" * 60)
        
        passed = sum(1 for result in self.test_results if "✅ PASS" in result['status'])
        failed = sum(1 for result in self.test_results if "❌ FAIL" in result['status'])
        total = len(self.test_results)
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed} ✅")
        print(f"Failed: {failed} ❌")
        print(f"Success Rate: {(passed/total*100):.1f}%" if total > 0 else "No tests run")
        
        if failed > 0:
            print("\n❌ FAILED TESTS:")
            for result in self.test_results:
                if "❌ FAIL" in result['status']:
                    print(f"   • {result['test']}: {result['message']}")
        
        print("\n📋 DETAILED RESULTS:")
        for result in self.test_results:
            print(f"{result['status']}: {result['test']} - {result['message']}")

if __name__ == "__main__":
    tester = AdditionalPDFConverterTester()
    tester.run_additional_tests()