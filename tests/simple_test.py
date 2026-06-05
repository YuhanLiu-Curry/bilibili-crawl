import sys
import time

with open('test_result.txt', 'w', encoding='utf-8') as f:
    f.write("Step 1: Starting\n")
    f.flush()
    
    time.sleep(1)
    
    f.write("Step 2: Testing basic imports\n")
    f.flush()
    
    try:
        import pandas as pd
        f.write("✓ pandas imported\n")
    except Exception as e:
        f.write(f"✗ pandas failed: {e}\n")
    f.flush()
    
    try:
        import numpy as np
        f.write("✓ numpy imported\n")
    except Exception as e:
        f.write(f"✗ numpy failed: {e}\n")
    f.flush()
    
    f.write("\nStep 3: Testing torch import\n")
    f.flush()
    
    try:
        import torch
        f.write(f"✓ torch imported, version: {torch.__version__}\n")
    except Exception as e:
        f.write(f"✗ torch failed: {e}\n")
    f.flush()
    
    f.write("\nStep 4: Testing transformers import\n")
    f.flush()
    
    try:
        from transformers import AutoTokenizer
        f.write("✓ transformers AutoTokenizer imported\n")
    except Exception as e:
        f.write(f"✗ transformers failed: {e}\n")
    f.flush()
    
    f.write("\n=== Done ===")

print("Script completed")
