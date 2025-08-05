#!/usr/bin/env python3
"""
Master test runner for all tool-related tests.
Runs comprehensive test suite for the simplified tool interface.
"""

import subprocess
import sys
import time
from typing import List, Tuple


def run_test_file(file_path: str) -> Tuple[bool, str, float]:
    """Run a test file and return (success, output, duration)"""
    print(f"\n{'='*80}")
    print(f"Running {file_path}...")
    print('='*80)
    
    start_time = time.time()
    
    try:
        result = subprocess.run(
            [sys.executable, file_path],
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        duration = time.time() - start_time
        output = result.stdout + result.stderr
        success = result.returncode == 0
        
        print(output)
        
        if success:
            print(f"✅ {file_path} PASSED in {duration:.1f}s")
        else:
            print(f"❌ {file_path} FAILED in {duration:.1f}s (exit code: {result.returncode})")
        
        return success, output, duration
        
    except subprocess.TimeoutExpired:
        duration = time.time() - start_time
        print(f"⏰ {file_path} TIMED OUT after {duration:.1f}s")
        return False, "Test timed out", duration
    
    except Exception as e:
        duration = time.time() - start_time
        print(f"💥 {file_path} CRASHED: {e}")
        return False, f"Test crashed: {e}", duration


def main():
    """Run all tool tests in sequence"""
    print("🧪 COMPREHENSIVE TOOL INTERFACE TEST SUITE")
    print("Testing the simplified tool interface for LLM compatibility")
    print(f"Start time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Test files in order of dependency
    test_files = [
        "test_tool_parsing_comprehensive.py",
        "test_tool_formatting.py", 
        "test_tool_execution_integration.py",
        "test_complete_tool_flow.py",
        "test_system_prompt.py"
    ]
    
    total_start_time = time.time()
    results = []
    
    for test_file in test_files:
        success, output, duration = run_test_file(test_file)
        results.append((test_file, success, duration, output))
    
    total_duration = time.time() - total_start_time
    
    # Print final summary
    print(f"\n{'='*80}")
    print("🏁 FINAL TEST SUMMARY")
    print('='*80)
    
    passed = sum(1 for _, success, _, _ in results if success)
    failed = len(results) - passed
    
    print(f"Total test files: {len(results)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Success rate: {passed/len(results)*100:.1f}%")
    print(f"Total duration: {total_duration:.1f}s")
    
    print(f"\n📋 Individual Results:")
    for test_file, success, duration, _ in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"  {status} {test_file:40} ({duration:.1f}s)")
    
    if failed > 0:
        print(f"\n⚠️  {failed} test file(s) failed. Check output above for details.")
        
        print(f"\n📝 Failed Test Details:")
        for test_file, success, duration, output in results:
            if not success:
                print(f"\n--- {test_file} ---")
                # Show last 20 lines of output for failed tests
                lines = output.split('\n')
                relevant_lines = lines[-20:] if len(lines) > 20 else lines
                print('\n'.join(relevant_lines))
        
        sys.exit(1)
    else:
        print(f"\n🎉 ALL TESTS PASSED!")
        print("The simplified tool interface is working correctly for LLMs.")
        print("\nKey improvements implemented:")
        print("  ✅ Single simple tool call format: USE_TOOL + PARAMETERS")
        print("  ✅ Clear slug vs display name distinction") 
        print("  ✅ Comprehensive multiline JSON parameter support")
        print("  ✅ Both web-search and web-fetch tools working")
        print("  ✅ Consistent formatting across Ollama and OpenAI backends")
        print("  ✅ Clear system prompt instructions")
        print("  ✅ End-to-end integration verified")
        
        sys.exit(0)


if __name__ == "__main__":
    main()