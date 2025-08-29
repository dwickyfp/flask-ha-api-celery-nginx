#!/usr/bin/env python3
"""
API Testing Script
Comprehensive testing for the HA API system including authentication, 
protected endpoints, and task submission.
"""

import requests
import json
import time
import sys
from datetime import datetime


class APITester:
    """API testing class with comprehensive test scenarios."""
    
    def __init__(self, base_url="http://localhost"):
        self.base_url = base_url
        self.access_token = None
        self.test_results = []
    
    def log(self, message, level="INFO"):
        """Log test messages."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {level}: {message}")
    
    def test_request(self, method, endpoint, data=None, headers=None, expected_status=200, description=""):
        """Make a test request and validate response."""
        url = f"{self.base_url}{endpoint}"
        
        try:
            if method.upper() == "GET":
                response = requests.get(url, headers=headers, timeout=10)
            elif method.upper() == "POST":
                response = requests.post(url, json=data, headers=headers, timeout=10)
            elif method.upper() == "PUT":
                response = requests.put(url, json=data, headers=headers, timeout=10)
            elif method.upper() == "DELETE":
                response = requests.delete(url, headers=headers, timeout=10)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            # Check status code
            status_ok = response.status_code == expected_status
            
            # Try to parse JSON response
            try:
                response_data = response.json()
            except json.JSONDecodeError:
                response_data = response.text
            
            # Log result
            status_text = "✅ PASS" if status_ok else "❌ FAIL"
            self.log(f"{status_text} {method} {endpoint} - {response.status_code} - {description}")
            
            if not status_ok:
                self.log(f"Expected: {expected_status}, Got: {response.status_code}", "ERROR")
                self.log(f"Response: {response_data}", "ERROR")
            
            # Store result
            self.test_results.append({
                'method': method,
                'endpoint': endpoint,
                'status_code': response.status_code,
                'expected_status': expected_status,
                'passed': status_ok,
                'description': description,
                'response': response_data
            })
            
            return response, response_data
            
        except requests.exceptions.ConnectionError:
            self.log(f"❌ FAIL {method} {endpoint} - Connection Error - {description}", "ERROR")
            self.test_results.append({
                'method': method,
                'endpoint': endpoint,
                'status_code': 0,
                'expected_status': expected_status,
                'passed': False,
                'description': description,
                'error': 'Connection Error'
            })
            return None, None
        except Exception as e:
            self.log(f"❌ FAIL {method} {endpoint} - {str(e)} - {description}", "ERROR")
            self.test_results.append({
                'method': method,
                'endpoint': endpoint,
                'status_code': 0,
                'expected_status': expected_status,
                'passed': False,
                'description': description,
                'error': str(e)
            })
            return None, None
    
    def get_auth_headers(self):
        """Get authentication headers."""
        if self.access_token:
            return {'Authorization': f'Bearer {self.access_token}'}
        return {}
    
    def test_health_endpoints(self):
        """Test health check endpoints."""
        self.log("Testing health endpoints...")
        
        # Test ping
        self.test_request("GET", "/health/ping", description="Health ping")
        
        # Test status
        self.test_request("GET", "/health/status", description="Health status")
        
        # Test API status
        self.test_request("GET", "/api/status", description="API status")
    
    def test_authentication(self):
        """Test authentication endpoints."""
        self.log("Testing authentication...")
        
        # Test registration
        user_data = {
            "username": "testuser2",
            "email": "test2@example.com",
            "password": "testpass123"
        }
        
        response, data = self.test_request(
            "POST", "/auth/register", 
            data=user_data, 
            expected_status=201,
            description="User registration"
        )
        
        # Test login with admin user
        login_data = {
            "username": "admin",
            "password": "admin123"
        }
        
        response, data = self.test_request(
            "POST", "/auth/login",
            data=login_data,
            description="Admin login"
        )
        
        if response and response.status_code == 200 and data:
            self.access_token = data.get('access_token')
            self.log("✅ Authentication token obtained")
        else:
            self.log("❌ Failed to obtain authentication token", "ERROR")
            return False
        
        # Test token validation
        self.test_request(
            "GET", "/auth/validate",
            headers=self.get_auth_headers(),
            description="Token validation"
        )
        
        # Test profile
        self.test_request(
            "GET", "/auth/profile",
            headers=self.get_auth_headers(),
            description="Get user profile"
        )
        
        return True
    
    def test_protected_endpoints(self):
        """Test protected API endpoints."""
        self.log("Testing protected endpoints...")
        
        if not self.access_token:
            self.log("❌ No authentication token available", "ERROR")
            return
        
        headers = self.get_auth_headers()
        
        # Test protected endpoint
        self.test_request(
            "GET", "/api/protected",
            headers=headers,
            description="Protected endpoint"
        )
        
        # Test users list
        self.test_request(
            "GET", "/api/users",
            headers=headers,
            description="List users"
        )
        
        # Test metrics
        self.test_request(
            "GET", "/api/metrics",
            headers=headers,
            description="API metrics"
        )
        
        # Test data processing
        processing_data = {
            "data": [1, 2, 3, 4, 5],
            "operation": "test"
        }
        
        self.test_request(
            "POST", "/api/data-processing",
            data=processing_data,
            headers=headers,
            description="Data processing"
        )
    
    def test_task_endpoints(self):
        """Test task management endpoints."""
        self.log("Testing task endpoints...")
        
        if not self.access_token:
            self.log("❌ No authentication token available", "ERROR")
            return
        
        headers = self.get_auth_headers()
        
        # Test task submission
        task_data = {
            "task_type": "sample",
            "data": {"test": "data"}
        }
        
        response, data = self.test_request(
            "POST", "/tasks/submit",
            data=task_data,
            headers=headers,
            expected_status=202,
            description="Submit sample task"
        )
        
        task_id = None
        if response and response.status_code == 202 and data:
            task_id = data.get('task_id')
            self.log(f"✅ Task submitted with ID: {task_id}")
        
        # Test data processing task
        processing_task_data = {
            "task_type": "data_processing",
            "data": ["item1", "item2", "item3"]
        }
        
        self.test_request(
            "POST", "/tasks/submit",
            data=processing_task_data,
            headers=headers,
            expected_status=202,
            description="Submit data processing task"
        )
        
        # Test notification task
        notification_task_data = {
            "task_type": "notification",
            "data": {
                "message": "Test notification",
                "recipient": "test@example.com"
            }
        }
        
        self.test_request(
            "POST", "/tasks/submit",
            data=notification_task_data,
            headers=headers,
            expected_status=202,
            description="Submit notification task"
        )
        
        # Wait a bit for tasks to start
        time.sleep(2)
        
        # Test task status
        if task_id:
            self.test_request(
                "GET", f"/tasks/status/{task_id}",
                headers=headers,
                description="Get task status"
            )
        
        # Test task history
        self.test_request(
            "GET", "/tasks/history",
            headers=headers,
            description="Get task history"
        )
        
        # Test task stats
        self.test_request(
            "GET", "/tasks/stats",
            headers=headers,
            description="Get task statistics"
        )
    
    def test_health_monitoring(self):
        """Test health monitoring endpoints."""
        self.log("Testing health monitoring...")
        
        if not self.access_token:
            self.log("❌ No authentication token available", "ERROR")
            return
        
        headers = self.get_auth_headers()
        
        # Test nodes status
        self.test_request(
            "GET", "/health/nodes",
            headers=headers,
            description="Get nodes status"
        )
        
        # Test health metrics
        self.test_request(
            "GET", "/health/metrics",
            headers=headers,
            description="Get health metrics"
        )
        
        # Test heartbeat trigger
        self.test_request(
            "POST", "/health/heartbeat",
            headers=headers,
            description="Trigger heartbeat"
        )
    
    def test_unauthorized_access(self):
        """Test unauthorized access to protected endpoints."""
        self.log("Testing unauthorized access...")
        
        # Test protected endpoints without token
        endpoints = [
            "/api/protected",
            "/api/users",
            "/api/metrics",
            "/tasks/submit",
            "/tasks/history",
            "/health/nodes"
        ]
        
        for endpoint in endpoints:
            self.test_request(
                "GET", endpoint,
                expected_status=401,
                description=f"Unauthorized access to {endpoint}"
            )
    
    def test_invalid_requests(self):
        """Test invalid request scenarios."""
        self.log("Testing invalid requests...")
        
        # Test invalid login
        invalid_login = {
            "username": "nonexistent",
            "password": "wrongpass"
        }
        
        self.test_request(
            "POST", "/auth/login",
            data=invalid_login,
            expected_status=401,
            description="Invalid login credentials"
        )
        
        # Test invalid task submission
        if self.access_token:
            headers = self.get_auth_headers()
            
            invalid_task = {
                "task_type": "invalid_type",
                "data": {}
            }
            
            self.test_request(
                "POST", "/tasks/submit",
                data=invalid_task,
                headers=headers,
                expected_status=400,
                description="Invalid task type"
            )
    
    def run_all_tests(self):
        """Run all test scenarios."""
        self.log("🚀 Starting comprehensive API tests...")
        self.log(f"Testing API at: {self.base_url}")
        
        # Test health endpoints (no auth required)
        self.test_health_endpoints()
        
        # Test unauthorized access
        self.test_unauthorized_access()
        
        # Test authentication
        if self.test_authentication():
            # Test protected endpoints
            self.test_protected_endpoints()
            
            # Test task endpoints
            self.test_task_endpoints()
            
            # Test health monitoring
            self.test_health_monitoring()
        
        # Test invalid requests
        self.test_invalid_requests()
        
        # Generate test report
        self.generate_report()
    
    def generate_report(self):
        """Generate test report."""
        self.log("📊 Generating test report...")
        
        total_tests = len(self.test_results)
        passed_tests = len([t for t in self.test_results if t['passed']])
        failed_tests = total_tests - passed_tests
        
        print("\n" + "="*60)
        print("📋 TEST REPORT")
        print("="*60)
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests} ✅")
        print(f"Failed: {failed_tests} ❌")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        print("="*60)
        
        if failed_tests > 0:
            print("\n❌ FAILED TESTS:")
            for test in self.test_results:
                if not test['passed']:
                    print(f"  - {test['method']} {test['endpoint']}: {test['description']}")
                    if 'error' in test:
                        print(f"    Error: {test['error']}")
                    else:
                        print(f"    Expected: {test['expected_status']}, Got: {test['status_code']}")
        
        print("\n" + "="*60)
        
        return passed_tests == total_tests


def main():
    """Main function."""
    import argparse
    
    parser = argparse.ArgumentParser(description='HA API Test Suite')
    parser.add_argument('--url', default='http://localhost', help='API base URL')
    parser.add_argument('--verbose', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    # Create tester instance
    tester = APITester(args.url)
    
    # Run tests
    success = tester.run_all_tests()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
