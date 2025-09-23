#!/usr/bin/env python
"""Benchmark using Apache Bench (ab) - tests servers sequentially to avoid performance impact."""

import subprocess
import re
import statistics
import time
import signal
import sys
import os
from typing import Dict, Any, List

try:
    from tabulate import tabulate
    HAS_TABULATE = True
except ImportError:
    HAS_TABULATE = False
    print("Warning: tabulate not installed. Install with: pip install tabulate")
    print("Using basic formatting instead.\n")

# Single port used for both servers (tested sequentially)
PORT = 8001
BASE_URL = f"http://127.0.0.1:{PORT}"

# Number of requests and concurrency
REQUESTS = 1000
CONCURRENCY = 10

def run_ab_test(url: str) -> Dict[str, Any] | None:
    """Run Apache Bench test and parse results."""
    try:
        cmd = [
            'ab',
            '-n', str(REQUESTS),
            '-c', str(CONCURRENCY),
            '-q',  # Quiet mode
            url
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.returncode != 0:
            return None
        
        output = result.stdout
        
        # Parse key metrics from ab output
        metrics = {}
        
        # Time per request (mean)
        match = re.search(r'Time per request:\s+([\d.]+)\s+\[ms\].*\(mean\)', output)
        if match:
            metrics['mean'] = float(match.group(1))
        
        # Min time
        match = re.search(r'Total:\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)', output)
        if match:
            metrics['min'] = float(match.group(2))
            metrics['median'] = float(match.group(4))
            metrics['max'] = float(match.group(5))
        
        # Requests per second
        match = re.search(r'Requests per second:\s+([\d.]+)', output)
        if match:
            metrics['rps'] = float(match.group(1))
        
        # Transfer rate
        match = re.search(r'Transfer rate:\s+([\d.]+)', output)
        if match:
            metrics['transfer_rate'] = float(match.group(1))
        
        # Percentage times
        percentiles = {}
        for line in output.split('\n'):
            if '%' in line and 'served within' not in line:
                parts = line.strip().split()
                if len(parts) >= 2:
                    try:
                        percent = int(parts[0].replace('%', ''))
                        time_ms = int(parts[1])
                        percentiles[f'p{percent}'] = time_ms
                    except:
                        continue
        
        metrics.update(percentiles)
        return metrics
        
    except subprocess.TimeoutExpired:
        print(f"Timeout testing {url}")
        return None
    except FileNotFoundError:
        print("Apache Bench (ab) not found. Please install it:")
        print("  Ubuntu/Debian: sudo apt-get install apache2-utils")
        print("  macOS: brew install httpd")
        print("  Fedora/RHEL: sudo dnf install httpd-tools")
        return None
    except Exception as e:
        print(f"Error testing {url}: {e}")
        return None

def format_number(n: float) -> str:
    """Format number with appropriate precision."""
    if n >= 1000:
        return f"{n:.0f}"
    elif n >= 10:
        return f"{n:.1f}"
    else:
        return f"{n:.2f}"

def start_server(server_type: str) -> subprocess.Popen | None:
    """Start a server and return the process."""
    try:
        if server_type == 'django':
            # Start Django server using ASGI application
            cmd = ['python', '-c', f'''
import sys
sys.path.insert(0, "..")
from benchmark.django_app.asgi import application
import uvicorn
uvicorn.run(application, host="127.0.0.1", port={PORT}, log_level="error")
''']
            print(f"  Starting Django server on port {PORT}...")
        else:
            # Modify FastAPI to use the same port
            cmd = ['python', '-c', f'''
import sys
sys.path.insert(0, "..")
from benchmark.fastapi_app import app
import uvicorn
uvicorn.run(app, host="127.0.0.1", port={PORT}, log_level="error")
''']
            print(f"  Starting FastAPI server on port {PORT}...")
        
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        time.sleep(3)  # Give server time to start

        # Check if server is responding
        test_url = f"{BASE_URL}/users/?count=1"
        result = subprocess.run(['curl', '-s', '-o', '/dev/null', '-w', '%{http_code}', test_url],
                              capture_output=True, text=True, timeout=10)
        if result.stdout == '200':
            print(f"    ✓ Server started successfully")
            return process
        else:
            print(f"    ✗ Server failed to start (HTTP {result.stdout})")
            # Get server output regardless of whether it's still running
            try:
                stdout, stderr = process.communicate(timeout=2)
                print(f"    Server stdout: {stdout}")
                print(f"    Server stderr: {stderr}")
            except subprocess.TimeoutExpired:
                if process.poll() is None:
                    print("    Server is still running but not responding")
                    # Try to get logs from a running server
                    try:
                        test_url_error = f"{BASE_URL}/users/?count=1"
                        error_result = subprocess.run(['curl', '-s', test_url_error],
                                                    capture_output=True, text=True, timeout=5)
                        print(f"    Server response: {error_result.stdout}")
                        print(f"    Server error response: {error_result.stderr}")
                    except Exception as e:
                        print(f"    Could not get server response: {e}")
                else:
                    print(f"    Server exited with code {process.returncode}")
            process.terminate()
            return None
            
    except Exception as e:
        print(f"    ✗ Error starting server: {e}")
        return None

def stop_server(process: subprocess.Popen):
    """Stop a server process."""
    if process:
        process.terminate()
        try:
            process.wait(timeout=2)
        except:
            process.kill()
        print("    ✓ Server stopped")

def print_table(data: List[List[str]], headers: List[str], title: str = None):
    """Print a formatted table."""
    if title:
        print(f"\n{title}")
        print("-" * 80)
    
    if HAS_TABULATE:
        print(tabulate(data, headers=headers, tablefmt='fancy_grid'))
    else:
        # Basic formatting without tabulate
        col_widths = []
        for i in range(len(headers)):
            max_width = len(headers[i])
            for row in data:
                if i < len(row):
                    max_width = max(max_width, len(str(row[i])))
            col_widths.append(max_width + 2)
        
        # Print headers
        header_line = ""
        for i, header in enumerate(headers):
            header_line += str(header).ljust(col_widths[i])
        print(header_line)
        print("-" * sum(col_widths))
        
        # Print data
        for row in data:
            row_line = ""
            for i, cell in enumerate(row):
                if i < len(col_widths):
                    row_line += str(cell).ljust(col_widths[i])
            print(row_line)

def run_benchmark():
    """Run the benchmark comparison - testing servers sequentially."""
    endpoints = [
        # dj-msgspec vs FastAPI - the main comparison
        ('/users/?count=100', '100 Users (dj-msgspec)'),
        ('/users/?count=1000', '1000 Users (dj-msgspec)'),
        ('/posts/?count=100', '100 Posts (dj-msgspec)'),
        ('/posts/?count=1000', '1000 Posts (dj-msgspec)'),
        ('/products/?count=100', '100 Products (dj-msgspec)'),
        ('/mixed/', 'Mixed Data (dj-msgspec)'),
    ]
    
    print("\n" + "="*80)
    print("🚀 DJ-MSGSPEC vs FASTAPI: JSON SERIALIZATION PERFORMANCE")
    print("   Benchmarking Django with dj-msgspec (@json) decorators vs FastAPI")
    print(f"   Requests: {REQUESTS} | Concurrency: {CONCURRENCY} | Port: {PORT}")
    print("="*80)
    
    # Store results for each framework
    django_results = {}
    fastapi_results = {}
    
    # Test Django first
    print("\n" + "="*50)
    print("📦 TESTING DJANGO+MSGSPEC")
    print("="*50)
    
    django_process = start_server('django')
    if django_process:
        for path, name in endpoints:
            print(f"\n  Testing endpoint: {name}")
            url = f"{BASE_URL}{path}"
            stats = run_ab_test(url)
            if stats:
                django_results[name] = stats
                print(f"    Mean: {format_number(stats['mean'])}ms | RPS: {format_number(stats.get('rps', 0))}")
        stop_server(django_process)
    else:
        print("  ❌ Could not start Django server")
        return
    
    # Cool down period
    print("\n  Waiting 5 seconds before testing next framework...")
    time.sleep(5)
    
    # Test FastAPI
    print("\n" + "="*50)
    print("📦 TESTING FASTAPI")
    print("="*50)
    
    fastapi_process = start_server('fastapi')
    if fastapi_process:
        for path, name in endpoints:
            print(f"\n  Testing endpoint: {name}")
            url = f"{BASE_URL}{path}"
            stats = run_ab_test(url)
            if stats:
                fastapi_results[name] = stats
                print(f"    Mean: {format_number(stats['mean'])}ms | RPS: {format_number(stats.get('rps', 0))}")
        stop_server(fastapi_process)
    else:
        print("  ❌ Could not start FastAPI server")
        return
    
    # Compare results with better formatting
    print("\n" + "="*80)
    print("📊 DETAILED COMPARISON RESULTS")
    print("="*80)
    
    # Prepare comparison data
    comparison_data = []
    
    for name in django_results:
        if name not in fastapi_results:
            continue
            
        django_stats = django_results[name]
        fastapi_stats = fastapi_results[name]
        
        django_mean = django_stats['mean']
        fastapi_mean = fastapi_stats['mean']
        speedup = fastapi_mean / django_mean
        
        # Determine winner
        if speedup > 1:
            winner = "Django ✅"
            speed_diff = f"{speedup:.2f}x"
        else:
            winner = "FastAPI ✅"
            speed_diff = f"{1/speedup:.2f}x"
        
        comparison_data.append([
            name,
            f"{django_mean:.2f}ms",
            f"{fastapi_mean:.2f}ms",
            winner,
            speed_diff
        ])
    
    # Print main comparison table
    headers = ['Endpoint', 'Django+msgspec', 'FastAPI', 'Winner', 'Speed Diff']
    print_table(comparison_data, headers)
    
    # Group results by type
    print("\n" + "="*80)
    print("📈 PERFORMANCE BY ENDPOINT TYPE")
    print("="*80)
    
    # Analyze dj-msgspec endpoints (main comparison)
    msgspec_data = []
    for name in django_results:
        if 'dj-msgspec' in name and name in fastapi_results:
            django_stats = django_results[name]
            fastapi_stats = fastapi_results[name]
            speedup = fastapi_stats['mean'] / django_stats['mean']

            msgspec_data.append([
                name.replace(' (dj-msgspec)', ''),
                f"{django_stats['mean']:.2f}ms",
                f"{fastapi_stats['mean']:.2f}ms",
                f"{speedup:.2f}x" if speedup > 1 else f"{1/speedup:.2f}x",
                "Django" if speedup > 1 else "FastAPI"
            ])

    if msgspec_data:
        headers = ['Test', 'Django+dj-msgspec', 'FastAPI', 'Factor', 'Faster']
        print_table(msgspec_data, headers, "🚀 dj-msgspec vs FastAPI Performance:")
    
    
    # Overall summary focused on dj-msgspec vs FastAPI
    if django_results and fastapi_results:
        print("\n" + "="*80)
        print("🏆 DJ-MSGSPEC vs FASTAPI: THE RESULTS")
        print("="*80)

        summary_data = []

        # dj-msgspec endpoints (main comparison)
        django_msgspec = [django_results[k]['mean'] for k in django_results if 'dj-msgspec' in k]
        fastapi_msgspec = [fastapi_results[k]['mean'] for k in fastapi_results if 'dj-msgspec' in k and k in django_results]
        if django_msgspec and fastapi_msgspec:
            django_msgspec_avg = statistics.mean(django_msgspec)
            fastapi_msgspec_avg = statistics.mean(fastapi_msgspec)
            msgspec_speedup = fastapi_msgspec_avg / django_msgspec_avg
            summary_data.append([
                "dj-msgspec (@json)",
                f"{django_msgspec_avg:.2f}ms",
                f"{fastapi_msgspec_avg:.2f}ms",
                f"{msgspec_speedup:.2f}x" if msgspec_speedup > 1 else f"{1/msgspec_speedup:.2f}x",
                "Django 🏆" if msgspec_speedup > 1 else "FastAPI 🏆"
            ])



        headers = ['Category', 'Django Avg', 'FastAPI Avg', 'Speed Factor', 'Winner']
        print_table(summary_data, headers)
        
        # Throughput comparison
        django_rps = [s['rps'] for s in django_results.values() if 'rps' in s]
        fastapi_rps = [s['rps'] for s in fastapi_results.values() if 'rps' in s]
        
        if django_rps and fastapi_rps:
            django_avg_rps = statistics.mean(django_rps)
            fastapi_avg_rps = statistics.mean(fastapi_rps)
            rps_ratio = django_avg_rps / fastapi_avg_rps
            
            print(f"\n🚀 Throughput Comparison:")
            print(f"  Django+msgspec: {format_number(django_avg_rps)} req/s")
            print(f"  FastAPI:        {format_number(fastapi_avg_rps)} req/s")
            
            if rps_ratio > 1:
                print(f"  → Django handles {rps_ratio:.2f}x more requests/sec")
            else:
                print(f"  → FastAPI handles {1/rps_ratio:.2f}x more requests/sec")

if __name__ == '__main__':
    print("\n📝 SEQUENTIAL BENCHMARK")
    print("-"*50)
    print("This script will:")
    print("1. Start Django server and test all endpoints")
    print("2. Stop Django server")
    print("3. Start FastAPI server and test all endpoints")
    print("4. Stop FastAPI server")
    print("5. Compare results")
    print("\nThis ensures no performance interference between servers.")
    print("\nRequirements:")
    print("- Apache Bench (ab) installed")
    print("- Dependencies: pip install -r ../requirements-benchmark.txt")
    
    input("\nPress Enter to start sequential benchmark...")
    
    run_benchmark()
    print("\nBenchmark complete!")
