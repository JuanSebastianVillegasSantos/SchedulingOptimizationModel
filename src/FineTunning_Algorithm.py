"""
Fine-tuning module for ACO parameter optimization.
Helps select the best parameters for the Optimization Algorithm.
"""

import numpy as np
import pandas as pd
from itertools import product
import sys
import os
from datetime import datetime

# Add parent directory to path to import optimization algorithm
current_dir = os.path.dirname(__file__)
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from src.OptimizationAlgorithm_NEW import CapacitatedTimeWindowACO


def get_parameter_range(param_name, param_type='int'):
    """
    Ask user for min, max, and step size for a parameter.
    
    Args:
        param_name: Name of the parameter
        param_type: 'int' or 'float'
    
    Returns:
        List of values for the parameter
    """
    print(f"\n--- {param_name} ---")
    
    while True:
        try:
            min_val = float(input(f"  Minimum value: "))
            max_val = float(input(f"  Maximum value: "))
            step = float(input(f"  Step size: "))
            
            if max_val < min_val:
                print("  Error: Maximum must be greater than or equal to minimum.")
                continue
            if step <= 0:
                print("  Error: Step size must be positive.")
                continue
            
            # Generate range
            if param_type == 'int':
                values = list(range(int(min_val), int(max_val) + 1, int(step)))
            else:
                values = list(np.arange(min_val, max_val + step/2, step))
                values = [round(v, 4) for v in values]  # Round to avoid floating point issues
            
            if len(values) == 0:
                print("  Error: No values generated. Check your min, max, and step.")
                continue
            
            return values
        except ValueError:
            print("  Error: Please enter valid numbers.")
        except Exception as e:
            print(f"  Error: {e}")


def setup_parameter_grid():
    """
    Interactively setup parameter grid for ACO fine-tuning.
    
    Returns:
        Tuple of (parameter_grid, exact_model_cost)
        - parameter_grid: Dictionary with parameter names as keys and lists of values to test
        - exact_model_cost: Float value of the total cost from the exact model (benchmark)
    """
    print("\n" + "="*70)
    print("ACO PARAMETER FINE-TUNING SETUP")
    print("="*70)
    
    # Ask for exact model objective value
    while True:
        try:
            exact_model_cost = float(input("\nEnter the Total Cost from the exact model (benchmark): $"))
            if exact_model_cost <= 0:
                print("Error: Cost must be positive.")
                continue
            break
        except ValueError:
            print("Error: Please enter a valid number.")
        except Exception as e:
            print(f"Error: {e}")
    
    print(f"\nExact Model Benchmark Cost: ${exact_model_cost:,.2f}")
    print("="*70)
    print("Please specify the range for each parameter.")
    print("="*70)
    
    param_grid = {}
    
    # Get ranges for each parameter
    param_grid['n_ants'] = get_parameter_range('n_ants', 'int')
    param_grid['n_iterations'] = get_parameter_range('n_iterations', 'int')
    param_grid['alpha'] = get_parameter_range('alpha', 'float')
    param_grid['beta'] = get_parameter_range('beta', 'float')
    param_grid['evaporation_rate'] = get_parameter_range('evaporation_rate', 'float')
    param_grid['pheromone_intensity'] = get_parameter_range('pheromone_intensity', 'float')
    
    # Print summary
    print("\n" + "="*70)
    print("PARAMETER GRID SUMMARY")
    print("="*70)
    print(f"\nExact Model Benchmark: ${exact_model_cost:,.2f}")
    
    for param_name, values in param_grid.items():
        print(f"\n{param_name}:")
        print(f"  Values: {values}")
        print(f"  Count: {len(values)}")
    
    total_combinations = 1
    for values in param_grid.values():
        total_combinations *= len(values)
    
    print(f"\nTotal parameter combinations to test: {total_combinations:,}")
    print("="*70 + "\n")
    
    return param_grid, exact_model_cost


def generate_parameter_combinations(param_grid):
    """
    Generate all possible combinations of parameters from the grid.
    
    Args:
        param_grid: Dictionary with parameter names as keys and lists of values
    
    Returns:
        DataFrame with all parameter combinations
    """
    print("\n" + "="*70)
    print("GENERATING PARAMETER COMBINATIONS")
    print("="*70)
    
    # Get parameter names and their values
    param_names = list(param_grid.keys())
    param_values = [param_grid[name] for name in param_names]
    
    # Generate all combinations using itertools.product
    combinations = list(product(*param_values))
    
    # Create DataFrame
    combinations_df = pd.DataFrame(combinations, columns=param_names)
    
    # Add an ID column
    combinations_df.insert(0, 'combination_id', range(1, len(combinations_df) + 1))
    
    print(f"\nGenerated {len(combinations_df):,} parameter combinations")
    print(f"\nDataFrame shape: {combinations_df.shape}")
    print("\nDataFrame info:")
    print(combinations_df.info())
    print("\nFirst 10 combinations:")
    print(combinations_df.head(10))
    print("\nLast 10 combinations:")
    print(combinations_df.tail(10))
    print("="*70 + "\n")
    
    return combinations_df


def run_parameter_tuning(combinations_df, exact_model_cost, model_inputs, distances_df, base_parameters_df, depots, orders_df, late_penalty=100.0):
    """
    Run optimization for each parameter combination and store results.
    
    Args:
        combinations_df: DataFrame with parameter combinations
        exact_model_cost: Benchmark cost from exact model
        model_inputs: Model inputs dataframe for optimization
        distances_df: Distance/cost matrix dataframe
        base_parameters_df: Base parameters dataframe (non-ACO parameters like depot, capacity)
        depots: List of depot locations
        late_penalty: Cost for late arrivals
    
    Returns:
        DataFrame with results including ACO cost and percentage difference
    """
    print("\n" + "="*70)
    print("RUNNING PARAMETER TUNING")
    print("="*70)
    print(f"Testing {len(combinations_df)} parameter combinations...")
    print(f"Benchmark cost: ${exact_model_cost:,.2f}")
    print("="*70 + "\n")
    
    # Create results dataframe (copy of combinations)
    results_df = combinations_df.copy()
    
    # Add columns for results
    results_df['aco_cost'] = 0.0
    results_df['percentage_diff'] = 0.0
    results_df['status'] = ''
    
    # Process each combination
    for idx, row in results_df.iterrows():
        combination_id = row['combination_id']
        
        print(f"\n{'='*70}")
        print(f"Testing combination {combination_id}/{len(results_df)}")
        print(f"{'='*70}")
        print(f"Parameters: n_ants={row['n_ants']}, n_iterations={row['n_iterations']}, "
              f"alpha={row['alpha']}, beta={row['beta']}, "
              f"evaporation_rate={row['evaporation_rate']}, pheromone_intensity={row['pheromone_intensity']}")
        
        try:
            # Create modified parameters dataframe with current ACO parameters
            params_df = base_parameters_df.copy()
            
            # Update ACO parameters in the dataframe
            param_mapping = {
                'n_ants': row['n_ants'],
                'n_iterations': row['n_iterations'],
                'alpha': row['alpha'],
                'beta': row['beta'],
                'evaporation_rate': row['evaporation_rate'],
                'pheromone_intensity': row['pheromone_intensity']
            }
            
            for param_name, param_value in param_mapping.items():
                mask = params_df['Parameter'] == param_name
                if mask.any():
                    params_df.loc[mask, 'Value'] = param_value
                else:
                    # Add parameter if it doesn't exist
                    new_row = pd.DataFrame({'Parameter': [param_name], 'Value': [param_value]})
                    params_df = pd.concat([params_df, new_row], ignore_index=True)
            
            # Initialize solver with current parameters
            solver = CapacitatedTimeWindowACO(
                model_inputs=model_inputs,
                model_parameters=params_df,
                distances_df=distances_df,
                depots=depots,
                orders_df=orders_df,
                late_penalty=late_penalty
            )
            
            # Run optimization
            solution = solver.run()
            
            # Extract cost
            aco_cost = solution['best_cost']
            
            # Calculate percentage difference
            percentage_diff = ((aco_cost - exact_model_cost) / exact_model_cost) * 100
            
            # Store results
            results_df.at[idx, 'aco_cost'] = aco_cost
            results_df.at[idx, 'percentage_diff'] = percentage_diff
            results_df.at[idx, 'status'] = 'SUCCESS'
            
            print(f"\nACO Cost: ${aco_cost:,.2f}")
            print(f"Exact Model Cost: ${exact_model_cost:,.2f}")
            print(f"Difference: {percentage_diff:+.2f}%")
            
        except Exception as e:
            print(f"\nERROR: {e}")
            results_df.at[idx, 'status'] = f'FAILED: {str(e)[:50]}'
            results_df.at[idx, 'aco_cost'] = float('inf')
            results_df.at[idx, 'percentage_diff'] = float('inf')
    
    # Sort by absolute value of percentage difference (best solutions first)
    results_df['abs_percentage_diff'] = results_df['percentage_diff'].abs()
    results_df = results_df.sort_values('abs_percentage_diff').reset_index(drop=True)
    
    print("\n" + "="*70)
    print("TUNING COMPLETE")
    print("="*70)
    print(f"\nTotal combinations tested: {len(results_df)}")
    print(f"Successful runs: {(results_df['status'] == 'SUCCESS').sum()}")
    print(f"Failed runs: {(results_df['status'] != 'SUCCESS').sum()}")
    
    # Show top 5 results
    print("\nTop 5 parameter combinations (sorted by absolute percentage difference):")
    print(results_df[['combination_id', 'n_ants', 'n_iterations', 'alpha', 'beta', 
                      'evaporation_rate', 'pheromone_intensity', 'aco_cost', 'percentage_diff', 'abs_percentage_diff']].head())
    
    print("="*70 + "\n")
    
    # Save results to CSV
    # Get timestamp for filename
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    
    # Create output directory path
    output_dir = os.path.join(parent_dir, "results", "Model_Tunning_Results")
    os.makedirs(output_dir, exist_ok=True)
    
    # Create filename
    output_filename = f"Tunning_Results_{timestamp}.csv"
    output_path = os.path.join(output_dir, output_filename)
    
    # Save to CSV
    results_df.to_csv(output_path, index=False)
    
    print(f"Results saved to: {output_path}")
    print("="*70 + "\n")
    
    return results_df


if __name__ == "__main__":
    # For testing purposes
    param_grid, exact_model_cost = setup_parameter_grid()
    print(f"Testing complete - Exact Model Cost: ${exact_model_cost:,.2f}")
    
    # Generate combinations
    combinations_df = generate_parameter_combinations(param_grid)
    print(f"\nGenerated combinations dataframe with {len(combinations_df)} rows")
