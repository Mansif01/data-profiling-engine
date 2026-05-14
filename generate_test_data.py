import pandas as pd
import numpy as np

data = {
    'User_ID': range(1, 101),
    'Age': np.random.randint(18, 65, size=100).tolist(),
    'Salary': (np.random.normal(50000, 10000, 100)).tolist(),
    'Department': ['HR', 'IT', 'Sales', 'IT'] * 25,
    'Join_Date': ['2023-01-01'] * 100,
    'Feedback': ["User comment number " + str(i) for i in range(100)]
}

df = pd.DataFrame(data)

# MANUALLY INSERT THE "TEST CASES"
df.loc[0, 'Age'] = np.nan        # Real Null (Will be detected)
df.loc[1, 'Salary'] = 1000000    # Extreme Outlier (Box plot test)
df.loc[2, 'Department'] = ""     # Empty string (Missing test)

df.to_csv('validation_master.csv', index=False)