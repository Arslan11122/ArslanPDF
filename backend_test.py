#!/usr/bin/env python3
"""
Backend API Tests for PDF Converter
Tests all conversion endpoints, file validation, and error handling
"""

import requests
import json
import time
import os
import tempfile
from pathlib import Path
from PIL import Image
import io

# Get backend URL from environment
BACKEND_URL = "https://convert-maestro.preview.emergentagent.com/api"

class PDFConverterTester:
    def __init__(self):
        self.backend_url = BACKEND_URL
        self.test_results = []
        self.job_ids = []  # Track job IDs for cleanup
        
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
    
    def create_test_files(self):
        """Create test files for conversion testing"""
        test_files = {}
        
        # Create text file
        txt_content = """Sample Text Document for PDF Conversion
        
This is a test document that contains multiple paragraphs.

It includes various formatting elements:
- Line breaks
- Multiple paragraphs
- Special characters: àáâãäåæçèéêë
- Numbers: 123456789
- Symbols: !@#$%^&*()

This text file will be converted to PDF format to test the txt-to-pdf conversion functionality.

End of test document."""
        
        txt_file = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8')
        txt_file.write(txt_content)
        txt_file.close()
        test_files['txt'] = txt_file.name
        
        # Create test image (PNG)
        img = Image.new('RGB', (800, 600), color='lightblue')
        # Add some text-like pattern
        for i in range(0, 800, 50):
            for j in range(0, 600, 50):
                if (i + j) % 100 == 0:
                    for x in range(i, min(i+40, 800)):
                        for y in range(j, min(j+20, 600)):
                            img.putpixel((x, y), (0, 0, 0))
        
        png_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
        img.save(png_file.name, 'PNG')
        png_file.close()
        test_files['png'] = png_file.name
        
        # Create test image (JPG)
        jpg_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
        img.save(jpg_file.name, 'JPEG')
        jpg_file.close()
        test_files['jpg'] = jpg_file.name
        
        return test_files
    
    def cleanup_test_files(self, test_files):
        """Clean up temporary test files"""
        for file_path in test_files.values():
            try:
                os.unlink(file_path)
            except:
                pass
    
    def test_basic_connectivity(self):
        """Test basic API connectivity"""
        try:
            response = requests.get(f"{self.backend_url}/", timeout=10)
            if response.status_code == 200:
                self.log_result("Basic Connectivity", True, "API is accessible")
                return True
            else:
                self.log_result("Basic Connectivity", False, f"API returned status {response.status_code}")
                return False
        except Exception as e:
            self.log_result("Basic Connectivity", False, f"Connection failed: {str(e)}")
            return False
    
    def test_file_validation(self, test_files):
        """Test file validation with correct and incorrect file types"""
        
        # Test valid txt file
        try:
            with open(test_files['txt'], 'rb') as f:
                files = {'file': ('test.txt', f, 'text/plain')}
                response = requests.post(f"{self.backend_url}/convert/txt-to-pdf", files=files, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success') and data.get('job_id'):
                    self.job_ids.append(data['job_id'])
                    self.log_result("File Validation - Valid TXT", True, "Valid txt file accepted", 
                                  {"job_id": data['job_id'], "filename": data.get('original_filename')})
                else:
                    self.log_result("File Validation - Valid TXT", False, "Valid file rejected", data)
            else:
                self.log_result("File Validation - Valid TXT", False, f"HTTP {response.status_code}", 
                              {"response": response.text})
        except Exception as e:
            self.log_result("File Validation - Valid TXT", False, f"Request failed: {str(e)}")
        
        # Test invalid file type (txt file to image endpoint)
        try:
            with open(test_files['txt'], 'rb') as f:
                files = {'files': [('test.txt', f, 'text/plain')]}
                response = requests.post(f"{self.backend_url}/convert/image-to-pdf", files=files, timeout=30)
            
            if response.status_code == 400:
                self.log_result("File Validation - Invalid Type", True, "Invalid file type correctly rejected")
            else:
                self.log_result("File Validation - Invalid Type", False, 
                              f"Expected 400, got {response.status_code}", {"response": response.text})
        except Exception as e:
            self.log_result("File Validation - Invalid Type", False, f"Request failed: {str(e)}")
    
    def test_txt_to_pdf_conversion(self, test_files):
        """Test text to PDF conversion process"""
        
        try:
            # Step 1: Upload file for conversion
            with open(test_files['txt'], 'rb') as f:
                files = {'file': ('sample_document.txt', f, 'text/plain')}
                response = requests.post(f"{self.backend_url}/convert/txt-to-pdf", files=files, timeout=30)
            
            if response.status_code != 200:
                self.log_result("TXT to PDF - Upload", False, f"Upload failed with status {response.status_code}", 
                              {"response": response.text})
                return
            
            data = response.json()
            if not data.get('success') or not data.get('job_id'):
                self.log_result("TXT to PDF - Upload", False, "Upload response invalid", data)
                return
            
            job_id = data['job_id']
            self.job_ids.append(job_id)
            self.log_result("TXT to PDF - Upload", True, "File uploaded successfully", 
                          {"job_id": job_id, "filename": data.get('original_filename')})
            
            # Step 2: Check conversion status (with polling)
            max_attempts = 20
            for attempt in range(max_attempts):
                try:
                    status_response = requests.get(f"{self.backend_url}/convert/status/{job_id}", timeout=10)
                    if status_response.status_code == 200:
                        status_data = status_response.json()
                        status = status_data.get('status')
                        
                        if status == 'completed':
                            self.log_result("TXT to PDF - Conversion", True, "Conversion completed successfully", 
                                          {"conversion_time": status_data.get('conversion_time'),
                                           "converted_filename": status_data.get('converted_filename')})
                            
                            # Step 3: Test download
                            download_response = requests.get(f"{self.backend_url}/convert/download/{job_id}", timeout=30)
                            if download_response.status_code == 200:
                                if download_response.headers.get('content-type') == 'application/octet-stream':
                                    content_length = len(download_response.content)
                                    self.log_result("TXT to PDF - Download", True, "PDF downloaded successfully", 
                                                  {"file_size": content_length})
                                else:
                                    self.log_result("TXT to PDF - Download", False, "Invalid content type", 
                                                  {"content_type": download_response.headers.get('content-type')})
                            else:
                                self.log_result("TXT to PDF - Download", False, f"Download failed: {download_response.status_code}")
                            break
                            
                        elif status == 'failed':
                            self.log_result("TXT to PDF - Conversion", False, "Conversion failed", 
                                          {"error": status_data.get('error_message')})
                            break
                        elif status in ['pending', 'processing']:
                            if attempt < max_attempts - 1:
                                time.sleep(2)  # Wait before next check
                                continue
                            else:
                                self.log_result("TXT to PDF - Conversion", False, "Conversion timeout", 
                                              {"final_status": status})
                        else:
                            self.log_result("TXT to PDF - Conversion", False, f"Unknown status: {status}", status_data)
                            break
                    else:
                        self.log_result("TXT to PDF - Status Check", False, f"Status check failed: {status_response.status_code}")
                        break
                except Exception as e:
                    if attempt == max_attempts - 1:
                        self.log_result("TXT to PDF - Status Check", False, f"Status check error: {str(e)}")
                    else:
                        time.sleep(2)
                        continue
                        
        except Exception as e:
            self.log_result("TXT to PDF - Upload", False, f"Upload error: {str(e)}")
    
    def test_image_to_pdf_conversion(self, test_files):
        """Test image to PDF conversion process"""
        
        # Test PNG to PDF
        try:
            with open(test_files['png'], 'rb') as f:
                files = {'files': [('test_image.png', f, 'image/png')]}
                response = requests.post(f"{self.backend_url}/convert/image-to-pdf", files=files, timeout=30)
            
            if response.status_code != 200:
                self.log_result("Image to PDF - PNG Upload", False, f"Upload failed: {response.status_code}", 
                              {"response": response.text})
                return
            
            data = response.json()
            if not data.get('success') or not data.get('job_id'):
                self.log_result("Image to PDF - PNG Upload", False, "Upload response invalid", data)
                return
            
            job_id = data['job_id']
            self.job_ids.append(job_id)
            self.log_result("Image to PDF - PNG Upload", True, "PNG uploaded successfully", 
                          {"job_id": job_id})
            
            # Check conversion status
            max_attempts = 15
            for attempt in range(max_attempts):
                try:
                    status_response = requests.get(f"{self.backend_url}/convert/status/{job_id}", timeout=10)
                    if status_response.status_code == 200:
                        status_data = status_response.json()
                        status = status_data.get('status')
                        
                        if status == 'completed':
                            self.log_result("Image to PDF - PNG Conversion", True, "PNG conversion completed", 
                                          {"conversion_time": status_data.get('conversion_time')})
                            break
                        elif status == 'failed':
                            self.log_result("Image to PDF - PNG Conversion", False, "PNG conversion failed", 
                                          {"error": status_data.get('error_message')})
                            break
                        elif status in ['pending', 'processing']:
                            if attempt < max_attempts - 1:
                                time.sleep(2)
                                continue
                            else:
                                self.log_result("Image to PDF - PNG Conversion", False, "PNG conversion timeout")
                        else:
                            self.log_result("Image to PDF - PNG Conversion", False, f"Unknown status: {status}")
                            break
                    else:
                        self.log_result("Image to PDF - PNG Status", False, f"Status check failed: {status_response.status_code}")
                        break
                except Exception as e:
                    if attempt == max_attempts - 1:
                        self.log_result("Image to PDF - PNG Status", False, f"Status error: {str(e)}")
                    else:
                        time.sleep(2)
                        continue
                        
        except Exception as e:
            self.log_result("Image to PDF - PNG Upload", False, f"PNG upload error: {str(e)}")
        
        # Test JPG to PDF
        try:
            with open(test_files['jpg'], 'rb') as f:
                files = {'files': [('test_image.jpg', f, 'image/jpeg')]}
                response = requests.post(f"{self.backend_url}/convert/image-to-pdf", files=files, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success') and data.get('job_id'):
                    self.job_ids.append(data['job_id'])
                    self.log_result("Image to PDF - JPG Upload", True, "JPG uploaded successfully")
                else:
                    self.log_result("Image to PDF - JPG Upload", False, "JPG upload response invalid", data)
            else:
                self.log_result("Image to PDF - JPG Upload", False, f"JPG upload failed: {response.status_code}")
                
        except Exception as e:
            self.log_result("Image to PDF - JPG Upload", False, f"JPG upload error: {str(e)}")
    
    def test_error_handling(self):
        """Test error handling scenarios"""
        
        # Test missing file
        try:
            response = requests.post(f"{self.backend_url}/convert/txt-to-pdf", files={}, timeout=10)
            if response.status_code == 422:  # FastAPI validation error
                self.log_result("Error Handling - Missing File", True, "Missing file correctly rejected")
            else:
                self.log_result("Error Handling - Missing File", False, f"Expected 422, got {response.status_code}")
        except Exception as e:
            self.log_result("Error Handling - Missing File", False, f"Request error: {str(e)}")
        
        # Test invalid job ID
        try:
            response = requests.get(f"{self.backend_url}/convert/status/invalid-job-id", timeout=10)
            if response.status_code == 404:
                self.log_result("Error Handling - Invalid Job ID", True, "Invalid job ID correctly rejected")
            else:
                self.log_result("Error Handling - Invalid Job ID", False, f"Expected 404, got {response.status_code}")
        except Exception as e:
            self.log_result("Error Handling - Invalid Job ID", False, f"Request error: {str(e)}")
    
    def test_endpoint_availability(self):
        """Test all conversion endpoints are available"""
        endpoints = [
            "/convert/word-to-pdf",
            "/convert/pdf-to-word", 
            "/convert/txt-to-pdf",
            "/convert/image-to-pdf",
            "/convert/excel-to-pdf"
        ]
        
        for endpoint in endpoints:
            try:
                # Test with empty request to check if endpoint exists
                response = requests.post(f"{self.backend_url}{endpoint}", files={}, timeout=10)
                # We expect 422 (validation error) not 404 (not found)
                if response.status_code in [422, 400]:  # Validation errors are expected
                    self.log_result(f"Endpoint Availability - {endpoint}", True, "Endpoint is available")
                elif response.status_code == 404:
                    self.log_result(f"Endpoint Availability - {endpoint}", False, "Endpoint not found")
                else:
                    self.log_result(f"Endpoint Availability - {endpoint}", True, f"Endpoint available (status: {response.status_code})")
            except Exception as e:
                self.log_result(f"Endpoint Availability - {endpoint}", False, f"Request error: {str(e)}")
    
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
    
    def run_all_tests(self):
        """Run all tests"""
        print("🚀 Starting PDF Converter Backend API Tests")
        print(f"Backend URL: {self.backend_url}")
        print("=" * 60)
        
        # Test basic connectivity first
        if not self.test_basic_connectivity():
            print("❌ Cannot connect to backend API. Stopping tests.")
            return
        
        # Create test files
        print("\n📁 Creating test files...")
        test_files = self.create_test_files()
        
        try:
            # Run all tests
            print("\n🔍 Testing endpoint availability...")
            self.test_endpoint_availability()
            
            print("\n📋 Testing file validation...")
            self.test_file_validation(test_files)
            
            print("\n📄 Testing TXT to PDF conversion...")
            self.test_txt_to_pdf_conversion(test_files)
            
            print("\n🖼️  Testing Image to PDF conversion...")
            self.test_image_to_pdf_conversion(test_files)
            
            print("\n⚠️  Testing error handling...")
            self.test_error_handling()
            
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
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        passed = sum(1 for result in self.test_results if "✅ PASS" in result['status'])
        failed = sum(1 for result in self.test_results if "❌ FAIL" in result['status'])
        total = len(self.test_results)
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed} ✅")
        print(f"Failed: {failed} ❌")
        print(f"Success Rate: {(passed/total*100):.1f}%")
        
        if failed > 0:
            print("\n❌ FAILED TESTS:")
            for result in self.test_results:
                if "❌ FAIL" in result['status']:
                    print(f"   • {result['test']}: {result['message']}")
        
        print("\n📋 DETAILED RESULTS:")
        for result in self.test_results:
            print(f"{result['status']}: {result['test']} - {result['message']}")

if __name__ == "__main__":
    tester = PDFConverterTester()
    tester.run_all_tests()