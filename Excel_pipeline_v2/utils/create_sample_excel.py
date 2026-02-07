# utils/create_sample_excel.py
"""Generate a sample Excel file for testing"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def create_sample_excel(filename="sample_data.xlsx"):
    """Create a sample Excel file with multiple sheets"""
    
    np.random.seed(42)
    
    # Sheet 1: Sales Data
    dates = [datetime(2024, 1, 1) + timedelta(days=i) for i in range(100)]
    sales_data = pd.DataFrame({
        'Date': dates,
        'Product': np.random.choice(['Laptop', 'Phone', 'Tablet', 'Monitor', 'Keyboard'], 100),
        'Quantity': np.random.randint(1, 50, 100),
        'Revenue': np.random.uniform(100, 5000, 100).round(2),
        'Region': np.random.choice(['North', 'South', 'East', 'West'], 100),
        'Customer_Satisfaction': np.random.uniform(1, 5, 100).round(1)
    })
    
    # Sheet 2: Employee Data
    employee_data = pd.DataFrame({
        'Employee_ID': range(1, 51),
        'Department': np.random.choice(['Sales', 'Engineering', 'Marketing', 'HR'], 50),
        'Salary': np.random.uniform(40000, 120000, 50).round(2),
        'Years_Experience': np.random.randint(0, 20, 50),
        'Performance_Score': np.random.uniform(60, 100, 50).round(1),
        'Is_Manager': np.random.choice([True, False], 50)
    })
    
    # Sheet 3: Product Inventory
    inventory_data = pd.DataFrame({
        'Product_Name': ['Laptop', 'Phone', 'Tablet', 'Monitor', 'Keyboard', 'Mouse', 'Headset'],
        'Stock_Quantity': [45, 120, 78, 34, 200, 150, 89],
        'Unit_Price': [999.99, 699.99, 399.99, 299.99, 49.99, 29.99, 79.99],
        'Supplier': ['TechCorp', 'PhoneCo', 'TechCorp', 'ScreenTech', 'KeyMakers', 'MouseHouse', 'AudioPro'],
        'Reorder_Level': [20, 50, 30, 15, 100, 75, 40]
    })
    
    # Write to Excel
    with pd.ExcelWriter(filename, engine='openpyxl') as writer:
        sales_data.to_excel(writer, sheet_name='Sales', index=False)
        employee_data.to_excel(writer, sheet_name='Employees', index=False)
        inventory_data.to_excel(writer, sheet_name='Inventory', index=False)
    
    print(f"✅ Sample Excel file created: {filename}")
    print(f"   - Sales: {len(sales_data)} rows, {len(sales_data.columns)} columns")
    print(f"   - Employees: {len(employee_data)} rows, {len(employee_data.columns)} columns")
    print(f"   - Inventory: {len(inventory_data)} rows, {len(inventory_data.columns)} columns")

if __name__ == "__main__":
    create_sample_excel()
