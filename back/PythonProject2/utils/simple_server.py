"""
简单的HTTP服务器测试
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json

class SimpleHTTPRequestHandler(BaseHTTPRequestHandler):
    
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            response = json.dumps({"name": "测试服务器", "status": "running"}).encode('utf-8')
            self.wfile.write(response)
        elif self.path == '/health':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            response = json.dumps({"status": "healthy", "message": "服务运行正常"}).encode('utf-8')
            self.wfile.write(response)
        else:
            self.send_response(404)
            self.end_headers()
    
    def do_POST(self):
        if self.path == '/api/qa/ask':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            response = {
                "code": 200,
                "message": "success",
                "data": {
                    "answer": f"这是一个测试回答：{data.get('question', '')}",
                    "session_id": data.get('session_id', 'test_session'),
                    "relevant_laws": [],
                    "similar_cases": []
                }
            }
            self.wfile.write(json.dumps(response).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

def run_server():
    host = '0.0.0.0'
    port = 8080
    server_address = (host, port)
    httpd = HTTPServer(server_address, SimpleHTTPRequestHandler)
    print(f"服务器启动在 http://{host}:{port}")
    httpd.serve_forever()

if __name__ == '__main__':
    run_server()
