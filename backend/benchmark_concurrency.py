import os
import sys
import time
import argparse
import threading
import subprocess
import socket
from datetime import datetime
import httpx
import psutil

# Add backend directory to sys.path to load config
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.config import settings

def is_port_open(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('127.0.0.1', port)) == 0

def find_uvicorn_process(spawned_pid=None):
    if spawned_pid:
        try:
            return psutil.Process(spawned_pid)
        except Exception:
            pass
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = proc.info.get('cmdline') or []
            cmd_str = " ".join(cmdline).lower()
            if "uvicorn" in cmd_str and "app.main:app" in cmd_str:
                return proc
        except Exception:
            pass
    return None

class ResourceMonitor:
    def __init__(self, process=None, interval=0.1):
        self.process = process
        self.interval = interval
        self.cpu_samples = []
        self.mem_samples = []
        self.stop_event = threading.Event()
        self._thread = None

    def start(self):
        # Warm up process cpu percent
        if self.process:
            try:
                self.process.cpu_percent(interval=None)
            except Exception:
                pass
        self.stop_event.clear()
        self._thread = threading.Thread(target=self._monitor)
        self._thread.daemon = True
        self._thread.start()

    def _monitor(self):
        while not self.stop_event.is_set():
            try:
                if self.process and self.process.is_running():
                    # RSS Memory in MB
                    mem = self.process.memory_info().rss / (1024 * 1024)
                    cpu = self.process.cpu_percent(interval=None)
                    self.mem_samples.append(mem)
                    self.cpu_samples.append(cpu)
                else:
                    # Fallback to system-wide
                    mem = psutil.virtual_memory().percent
                    cpu = psutil.cpu_percent(interval=None)
                    self.mem_samples.append(mem)
                    self.cpu_samples.append(cpu)
            except Exception:
                pass
            time.sleep(self.interval)

    def stop(self):
        self.stop_event.set()
        if self._thread:
            self._thread.join()
        
        avg_cpu = sum(self.cpu_samples) / len(self.cpu_samples) if self.cpu_samples else 0.0
        max_cpu = max(self.cpu_samples) if self.cpu_samples else 0.0
        avg_mem = sum(self.mem_samples) / len(self.mem_samples) if self.mem_samples else 0.0
        max_mem = max(self.mem_samples) if self.mem_samples else 0.0
        return {
            "avg_cpu": avg_cpu,
            "max_cpu": max_cpu,
            "avg_mem": avg_mem,
            "max_mem": max_mem
        }

def register_and_login_user(base_url):
    print("Registering and logging in benchmark user...")
    # Unique benchmark user
    email = f"benchmark_{int(time.time())}@insightos.ai"
    password = "SecurePassword123!"
    
    # 1. Register User
    reg_url = f"{base_url}/api/auth/register"
    reg_data = {
        "email": email,
        "password": password,
        "full_name": "Benchmark Runner",
        "role": "org_admin",
        "org_name": "Benchmark Org"
    }
    
    with httpx.Client(timeout=10.0) as client:
        try:
            resp = client.post(reg_url, json=reg_data)
            if resp.status_code not in [200, 201]:
                print(f"Registration status: {resp.status_code}, detail: {resp.text}")
        except Exception as e:
            print(f"Error during registration: {e}")
            
        # 2. Login User
        login_url = f"{base_url}/api/auth/login"
        login_data = {
            "username": email,
            "password": password
        }
        try:
            resp = client.post(login_url, data=login_data)
            if resp.status_code == 200:
                token = resp.json()["access_token"]
                print("Benchmark user authenticated successfully.")
                return {"Authorization": f"Bearer {token}"}
            else:
                print(f"Login failed: {resp.status_code}, detail: {resp.text}")
        except Exception as e:
            print(f"Error during login: {e}")
            
    return None

def simulate_user(user_id, base_url, headers):
    endpoints = [
        ("/api/dashboard", "GET /dashboard"),
        ("/api/benchmarks/", "GET /benchmarks"),
        ("/api/reports/", "GET /reports")
    ]
    results = []
    
    # Use single HTTP client to leverage connection reuse
    with httpx.Client(timeout=30.0) as client:
        for path, name in endpoints:
            start = time.time()
            try:
                resp = client.get(f"{base_url}{path}", headers=headers)
                latency = (time.time() - start) * 1000
                success = (resp.status_code == 200)
                status_code = resp.status_code
            except Exception as e:
                latency = (time.time() - start) * 1000
                success = False
                status_code = 0
                
            results.append({
                "user_id": user_id,
                "endpoint": name,
                "latency_ms": latency,
                "success": success,
                "status_code": status_code
            })
            
    return results

def run_benchmark_for_concurrency(concurrency_level, base_url, headers, monitor_proc):
    from concurrent.futures import ThreadPoolExecutor, as_completed
    
    print(f"\n--- Running Concurrency Load Test: {concurrency_level} Users ---")
    
    # Start resource monitor
    monitor = ResourceMonitor(process=monitor_proc)
    monitor.start()
    
    test_start = time.time()
    
    all_results = []
    with ThreadPoolExecutor(max_workers=concurrency_level) as executor:
        futures = {executor.submit(simulate_user, i, base_url, headers): i for i in range(concurrency_level)}
        for future in as_completed(futures):
            try:
                user_results = future.result()
                all_results.extend(user_results)
            except Exception as e:
                print(f"Worker generated exception: {e}")
                
    test_elapsed = time.time() - test_start
    resources = monitor.stop()
    
    # Calculate Latency Metrics
    latencies_by_endpoint = {}
    success_count = 0
    total_requests = len(all_results)
    
    for r in all_results:
        endpoint = r["endpoint"]
        if endpoint not in latencies_by_endpoint:
            latencies_by_endpoint[endpoint] = []
        latencies_by_endpoint[endpoint].append(r["latency_ms"])
        if r["success"]:
            success_count += 1
            
    reqs_per_sec = total_requests / test_elapsed if test_elapsed > 0 else 0.0
    
    print(f"Completed {total_requests} requests in {test_elapsed:.2f} seconds.")
    print(f"Throughput: {reqs_per_sec:.2f} req/sec | Success Rate: {success_count}/{total_requests} ({success_count/total_requests*100:.1f}%)")
    
    # Print metrics table
    print(f"{'Endpoint':<20} | {'Avg Latency (ms)':<18} | {'P95 Latency (ms)':<18}")
    print("-" * 62)
    
    endpoint_summaries = {}
    for endpoint, lats in latencies_by_endpoint.items():
        avg_lat = sum(lats) / len(lats) if lats else 0.0
        sorted_lats = sorted(lats)
        p95_lat = sorted_lats[int(len(sorted_lats) * 0.95)] if sorted_lats else 0.0
        print(f"{endpoint:<20} | {avg_lat:<18.2f} | {p95_lat:<18.2f}")
        endpoint_summaries[endpoint] = {"avg": avg_lat, "p95": p95_lat}
        
    # Process overall latencies
    all_lats = [r["latency_ms"] for r in all_results]
    overall_avg = sum(all_lats) / len(all_lats) if all_lats else 0.0
    all_lats_sorted = sorted(all_lats)
    overall_p95 = all_lats_sorted[int(len(all_lats_sorted) * 0.95)] if all_lats_sorted else 0.0
    
    print("-" * 62)
    print(f"{'OVERALL':<20} | {overall_avg:<18.2f} | {overall_p95:<18.2f}")
    
    # Resource metrics
    if monitor_proc:
        print(f"Backend Server CPU Usage  -> Average: {resources['avg_cpu']:.1f}% | Peak: {resources['max_cpu']:.1f}%")
        print(f"Backend Server RAM Usage  -> Average: {resources['avg_mem']:.1f} MB | Peak: {resources['max_mem']:.1f} MB")
    else:
        print(f"System-Wide CPU Usage -> Average: {resources['avg_cpu']:.1f}% | Peak: {resources['max_cpu']:.1f}%")
        print(f"System-Wide RAM Usage -> Average: {resources['avg_mem']:.1f}% | Peak: {resources['max_mem']:.1f}%")
        
    return {
        "concurrency": concurrency_level,
        "total_requests": total_requests,
        "elapsed_s": test_elapsed,
        "reqs_per_sec": reqs_per_sec,
        "success_rate": success_count / total_requests * 100.0,
        "avg_latency": overall_avg,
        "p95_latency": overall_p95,
        "avg_cpu": resources['avg_cpu'],
        "max_cpu": resources['max_cpu'],
        "avg_mem": resources['avg_mem'],
        "max_mem": resources['max_mem']
    }

def main():
    parser = argparse.ArgumentParser(description="InsightOS Concurrency Benchmark Runner")
    parser.add_argument("--url", type=str, default="http://127.0.0.1:8000", help="Base URL of backend server")
    args = parser.parse_args()
    
    base_url = args.url.rstrip('/')
    port = int(base_url.split(":")[-1]) if ":" in base_url else 80
    
    spawned_proc = None
    
    # Start server if not running
    if not is_port_open(port):
        print(f"Backend server is not running on port {port}. Starting backend server...")
        try:
            spawned_proc = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port), "--host", "127.0.0.1"],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            # Give server time to bind and startup
            for _ in range(10):
                time.sleep(1.0)
                if is_port_open(port):
                    break
            else:
                print("Error: Failed to start uvicorn backend server. Exiting.")
                sys.exit(1)
            print("Backend server started successfully.")
        except Exception as e:
            print(f"Failed to launch uvicorn: {e}")
            sys.exit(1)
    else:
        print(f"Connected to running backend server on port {port}.")
        
    # Get backend process for resource monitoring
    backend_proc = find_uvicorn_process(spawned_proc.pid if spawned_proc else None)
    if backend_proc:
        print(f"Monitoring backend process (PID {backend_proc.pid}).")
    else:
        print("Warning: Could not isolate backend process. Falling back to system-wide monitoring.")
        
    # Auth benchmark user
    headers = register_and_login_user(base_url)
    if not headers:
        print("Error: User authentication failed. Benchmark cancelled.")
        if spawned_proc:
            spawned_proc.terminate()
        sys.exit(1)
        
    # Warm-up request to trigger DB seeding and compile schemas cleanly before concurrency starts
    print("Sending warm-up requests to seed tenant database...")
    try:
        with httpx.Client(timeout=30.0) as client:
            client.get(f"{base_url}/api/dashboard", headers=headers)
            client.get(f"{base_url}/api/benchmarks/", headers=headers)
            client.get(f"{base_url}/api/reports/", headers=headers)
        print("Database warmed up successfully.")
    except Exception as e:
        print(f"Warning: warm-up failed: {e}")
        
    # Run tests
    results = []
    try:
        for concurrency in [10, 50, 100]:
            res = run_benchmark_for_concurrency(concurrency, base_url, headers, backend_proc)
            results.append(res)
    finally:
        if spawned_proc:
            print("Stopping spawned backend server...")
            spawned_proc.terminate()
            spawned_proc.wait()
            print("Spawned backend server stopped.")
            
    # Print Markdown Summary table
    print("\n==================================================")
    print("CONCURRENCY BENCHMARK SUMMARY TABLE")
    print("==================================================")
    print("| Users | Req/sec | Avg Latency (ms) | P95 Latency (ms) | Success Rate | Avg/Max CPU | Avg/Max RAM |")
    print("| --- | --- | --- | --- | --- | --- | --- |")
    for r in results:
        cpu_str = f"{r['avg_cpu']:.1f}%/{r['max_cpu']:.1f}%"
        if backend_proc:
            ram_str = f"{r['avg_mem']:.1f}MB/{r['max_mem']:.1f}MB"
        else:
            ram_str = f"{r['avg_mem']:.1f}%/{r['max_mem']:.1f}%"
        print(f"| {r['concurrency']} | {r['reqs_per_sec']:.1f} | {r['avg_latency']:.2f} ms | {r['p95_latency']:.2f} ms | {r['success_rate']:.1f}% | {cpu_str} | {ram_str} |")

if __name__ == "__main__":
    main()
