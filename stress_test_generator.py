import pandas as pd
import numpy as np
import time


def generate_stress_tests():
    # --- TEST 1: SCALABILITY (100,000 Rows) ---
    print("Generating Scalability Test (100k rows)...")
    start_time = time.time()

    n_rows = 100000
    scalability_data = {
        'ID': range(n_rows),
        'Metric_A': np.random.uniform(0, 100, n_rows),
        'Metric_B': np.random.normal(50, 10, n_rows),
        'Category': np.random.choice(['A', 'B', 'C', 'D'], n_rows),
        'Long_Text': ["This is a stress test for text rendering capacity." for _ in range(n_rows)]
    }

    df_scale = pd.DataFrame(scalability_data)
    df_scale.to_csv('stress_test_100k.csv', index=False)
    print(f"Done in {time.time() - start_time:.2f}s")

    # --- TEST 2: DATA INTEGRITY (The "Mixed Type" Trap) ---
    print("Generating Integrity Test (Mixed Types)...")

    integrity_data = {
        'Numeric_or_Text': [10, 20, "ERROR_STRING", 40, 50] * 20,  # Mixed types
        'Special_Chars_Header!@#$': np.random.rand(100),  # Messy headers
        'Mostly_Null': [np.nan] * 95 + [1, 2, 3, 4, 5],  # 95% missingness
        'Boundary_Dates': ['1900-01-01', '2099-12-31'] * 50  # Extreme dates
    }

    df_integrity = pd.DataFrame(integrity_data)
    df_integrity.to_csv('integrity_test_dirty.csv', index=False)
    print("Done!")


if __name__ == "__main__":
    generate_stress_tests()