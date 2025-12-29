"""
Main entry point for Scheduling Optimization Program
"""

####### Python Functions and Libraries #######
import sys
import traceback
import os
import time
from datetime import datetime

####### Module Imports #######

## dataProcessor module functions
from src.dataProcessor import read_orders_from_excel
from src.dataProcessor import read_service_times_from_excel
from src.dataProcessor import read_stop_charges_from_excel
from src.dataProcessor import read_time_windows_from_excel
from src.dataProcessor import create_demands_list
from src.dataProcessor import create_inputs_dataframe
from src.dataProcessor import read_parameters_model
from src.dataProcessor import read_late_penalty_from_excel
from src.dataProcessor import read_OD_Pairs
from src.dataProcessor import read_depots_list

## Optimization Algorithm
from src.OptimizationAlgorithm_NEW import CapacitatedTimeWindowACO
from src.FineTunning_Algorithm import setup_parameter_grid, generate_parameter_combinations, run_parameter_tuning
from src.FineTunning_Algorithm import generate_parameter_combinations
import src.visualization as viz

# Processing functions

def process_orders():
    """Execute the orders reading function and handle results"""
    try:
        # Get the path to Interface.xlsm (assuming it's in the root folder)
        current_dir = os.path.dirname(__file__)
        root_dir = os.path.dirname(current_dir)
        excel_file_path = os.path.join(root_dir, "Interface.xlsm")
        
        print(f"Looking for Excel file at: {excel_file_path}")
        
        # Check if file exists
        if not os.path.exists(excel_file_path):
            raise FileNotFoundError(f"Interface.xlsm not found at: {excel_file_path}")
        
        # Read orders from Excel
        orders_df = read_orders_from_excel(excel_file_path)
        
        if orders_df is not None:
            print("\n" + "="*50)
            print("ORDERS DATAFRAME SUCCESSFULLY LOADED")
            print("="*50)
            print(f"DataFrame shape: {orders_df.shape}")
            print(f"Columns: {list(orders_df.columns)}")
            print("\nDataFrame info:")
            print(orders_df.info())
            return True
        else:
            return False
            
    except Exception as e:
        print(f"ERROR in process_orders: {e}")
        return False

def process_ServiceTimes():
    """Execute the service times reading function and handle results"""
    try:
        # Get the path to Interface.xlsm (assuming it's in the root folder)
        current_dir = os.path.dirname(__file__)
        root_dir = os.path.dirname(current_dir)
        excel_file_path = os.path.join(root_dir, "Interface.xlsm")
        
        print(f"Looking for Excel file at: {excel_file_path}")
        
        # Check if file exists
        if not os.path.exists(excel_file_path):
            raise FileNotFoundError(f"Interface.xlsm not found at: {excel_file_path}")

        # Read service times from Excel
        serviceTimesdf = read_service_times_from_excel(excel_file_path)

        if serviceTimesdf is not None:
            print("\n" + "="*50)
            print("SERVICE TIMES DATAFRAME SUCCESSFULLY LOADED")
            print("="*50)
            print(f"DataFrame shape: {serviceTimesdf.shape}")
            print("\nDataFrame info:")
            print(serviceTimesdf.info())
            return True
        else:
            return False
            
    except Exception as e:
        print(f"ERROR in process_orders: {e}")
        return False

def process_stop_charges():
    """Execute the stop charges reading function and handle results"""
    try:
        # Get the path to Interface.xlsm (assuming it's in the root folder)
        current_dir = os.path.dirname(__file__)
        root_dir = os.path.dirname(current_dir)
        excel_file_path = os.path.join(root_dir, "Interface.xlsm")

        print(f"Looking for Excel file at: {excel_file_path}")

        # Check if file exists
        if not os.path.exists(excel_file_path):
            raise FileNotFoundError(f"Interface.xlsm not found at: {excel_file_path}")

        # Read stop charges from Excel
        stop_charges_df = read_stop_charges_from_excel(excel_file_path)

        if stop_charges_df is not None:
            print("\n" + "="*50)
            print("STOP CHARGES DATAFRAME SUCCESSFULLY LOADED")
            print("="*50)
            print(f"DataFrame shape: {stop_charges_df.shape}")
            print("\nDataFrame info:")
            print(stop_charges_df.info())
            return True
        else:
            return False

    except Exception as e:
        print(f"ERROR in process_orders: {e}")
        return False

def process_time_windows():
    """Execute the time windows reading function and handle results"""
    try:
        # Get the path to Interface.xlsm (assuming it's in the root folder)
        current_dir = os.path.dirname(__file__)
        root_dir = os.path.dirname(current_dir)
        excel_file_path = os.path.join(root_dir, "Interface.xlsm")

        print(f"Looking for Excel file at: {excel_file_path}")

        # Check if file exists
        if not os.path.exists(excel_file_path):
            raise FileNotFoundError(f"Interface.xlsm not found at: {excel_file_path}")

        # Read time windows from Excel
        time_windows_df = read_time_windows_from_excel(excel_file_path)

        if time_windows_df is not None:
            print("\n" + "="*50)
            print("TIME WINDOWS DATAFRAME SUCCESSFULLY LOADED")
            print("="*50)
            print(f"DataFrame shape: {time_windows_df.shape}")
            print("\nDataFrame info:")
            print(time_windows_df.info())
            return True
        else:
            return False

    except Exception as e:
        print(f"ERROR in process_time_windows: {e}")
        return False

def create_demands():
    """Execute the demands list creation function and handle results"""
    try:
        # Get the path to Interface.xlsm (assuming it's in the root folder)
        current_dir = os.path.dirname(__file__)
        root_dir = os.path.dirname(current_dir)
        excel_file_path = os.path.join(root_dir, "Interface.xlsm")

        print(f"Looking for Excel file at: {excel_file_path}")

        # Check if file exists
        if not os.path.exists(excel_file_path):
            raise FileNotFoundError(f"Interface.xlsm not found at: {excel_file_path}")

        # Read orders from Excel to create demands list
        orders_df = read_orders_from_excel(excel_file_path)

        if orders_df is not None:
            demands_list = create_demands_list(orders_df)
            print("\n" + "="*50)
            print("DEMANDS LIST SUCCESSFULLY CREATED")
            print("="*50)
            print(f"Number of demands: {len(demands_list)}")
            print("Dataframe Info:")
            print(demands_list.info())
            print ("First 5 demands:")
            print(demands_list.head())
            return True
        else:
            return False

    except Exception as e:
        print(f"ERROR in create_demands: {e}")
        return False

def create_inputs_of_model():
    """Execute the inputs dataframe creation function and handle results"""
    try:
        # Get the path to Interface.xlsm (assuming it's in the root folder)
        current_dir = os.path.dirname(__file__)
        root_dir = os.path.dirname(current_dir)
        excel_file_path = os.path.join(root_dir, "Interface.xlsm")

        print(f"Looking for Excel file at: {excel_file_path}")

        # Check if file exists
        if not os.path.exists(excel_file_path):
            raise FileNotFoundError(f"Interface.xlsm not found at: {excel_file_path}")

        # Read all necessary dataframes
        orders_df = read_orders_from_excel(excel_file_path)
        service_times_df = read_service_times_from_excel(excel_file_path)
        stop_charges_df = read_stop_charges_from_excel(excel_file_path)
        time_windows_df = read_time_windows_from_excel(excel_file_path)
        parameters_df = read_parameters_model(excel_file_path)
        depots_list = read_depots_list(excel_file_path)

        if orders_df is None or service_times_df is None or stop_charges_df is None or time_windows_df is None:
            raise Exception("One or more input dataframes could not be loaded.")
        if parameters_df is None:
            raise Exception("Parameters dataframe could not be loaded.")
        if depots_list is None or len(depots_list) == 0:
            raise Exception("Depots list could not be loaded or is empty.")

        inputs_df = create_inputs_dataframe(orders_df, service_times_df, stop_charges_df, time_windows_df, parameters_df, depots_list)

        print("\n" + "="*50)
        print("INPUTS DATAFRAME SUCCESSFULLY CREATED")
        print("="*50)
        print(f"DataFrame shape: {inputs_df.shape}")
        print("\nDataFrame info:")
        print(inputs_df.info())
        print("\nFirst 5 rows of Inputs DataFrame:")
        print(inputs_df.head())
        print("\nColumns:")
        print(inputs_df.columns)
        return True

    except Exception as e:
        print(f"ERROR in create_inputs_of_model: {e}")
        return False

def process_parameters_model():
    """Execute the parameters reading function and handle results"""
    try:
        # Get the path to Interface.xlsm (assuming it's in the root folder)
        current_dir = os.path.dirname(__file__)
        root_dir = os.path.dirname(current_dir)
        excel_file_path = os.path.join(root_dir, "Interface.xlsm")

        print(f"Looking for Excel file at: {excel_file_path}")

        # Check if file exists
        if not os.path.exists(excel_file_path):
            raise FileNotFoundError(f"Interface.xlsm not found at: {excel_file_path}")

        # Read parameters from Excel
        parameters_df = read_parameters_model(excel_file_path)

        if parameters_df is not None:
            print("\n" + "="*50)
            print("PARAMETERS DATAFRAME SUCCESSFULLY LOADED")
            print("="*50)
            print(parameters_df)
            return True
        else:
            return False

    except Exception as e:
        print(f"ERROR in process_time_windows: {e}")
        return False

def process_OD_Pairs():
    """Execute the OD Pairs reading function and handle results"""
    try:
        # Get the path to Interface.xlsm (assuming it's in the root folder)
        current_dir = os.path.dirname(__file__)
        root_dir = os.path.dirname(current_dir)
        excel_file_path = os.path.join(root_dir, "Interface.xlsm")

        print(f"Looking for Excel file at: {excel_file_path}")

        # Check if file exists
        if not os.path.exists(excel_file_path):
            raise FileNotFoundError(f"Interface.xlsm not found at: {excel_file_path}")

        # Read OD Pairs from Excel
        od_pairs_df = read_OD_Pairs(excel_file_path)

        if od_pairs_df is not None:
            print("\n" + "="*50)
            print("OD PAIRS DATAFRAME SUCCESSFULLY LOADED")
            print("="*50)
            print(f"DataFrame shape: {od_pairs_df.shape}")
            print("\nDataFrame info:")
            print(od_pairs_df.info())
            print("\nFirst 5 rows of OD Pairs DataFrame:")
            print(od_pairs_df.head())
            print("\nColumns:")
            print(od_pairs_df.columns)
            return True
        else:
            return False

    except Exception as e:
        print(f"ERROR in process_OD_Pairs: {e}")
        return False

def process_depots_list():
    """Execute the depots list reading function and handle results"""
    try:
        # Get the path to Interface.xlsm (assuming it's in the root folder)
        current_dir = os.path.dirname(__file__)
        root_dir = os.path.dirname(current_dir)
        excel_file_path = os.path.join(root_dir, "Interface.xlsm")

        print(f"Looking for Excel file at: {excel_file_path}")

        # Check if file exists
        if not os.path.exists(excel_file_path):
            raise FileNotFoundError(f"Interface.xlsm not found at: {excel_file_path}")

        # Read depots list from Excel
        depots_list = read_depots_list(excel_file_path)

        if depots_list is not None:
            print("\n" + "="*50)
            print("DEPOTS LIST SUCCESSFULLY LOADED")
            print("="*50)
            print(f"Number of depots: {len(depots_list)}")
            print("First 5 depots:")
            print(depots_list)
            return True
        else:
            return False

    except Exception as e:
        print(f"ERROR in process_depots_list: {e}")
        return False


# Optimization function

def run_optimization():
    """Run the ACO optimization algorithm"""
    try:
        # Get the path to Interface.xlsm
        current_dir = os.path.dirname(__file__)
        root_dir = os.path.dirname(current_dir)
        excel_file_path = os.path.join(root_dir, "Interface.xlsm")

        print(f"Looking for Excel file at: {excel_file_path}")

        # Check if file exists
        if not os.path.exists(excel_file_path):
            raise FileNotFoundError(f"Interface.xlsm not found at: {excel_file_path}")

        # Read all necessary dataframes
        print("\nLoading input data...")
        orders_df = read_orders_from_excel(excel_file_path)
        service_times_df = read_service_times_from_excel(excel_file_path)
        stop_charges_df = read_stop_charges_from_excel(excel_file_path)
        time_windows_df = read_time_windows_from_excel(excel_file_path)
        parameters_df = read_parameters_model(excel_file_path)
        late_penalty = read_late_penalty_from_excel(excel_file_path)
        distances_df = read_OD_Pairs(excel_file_path)
        depots_list = read_depots_list(excel_file_path)

        # Check if all dataframes loaded successfully
        if orders_df is None or service_times_df is None or stop_charges_df is None or time_windows_df is None:
            raise Exception("One or more input dataframes could not be loaded.")
        if parameters_df is None or distances_df is None:
            raise Exception("Parameters or distances dataframe could not be loaded.")
        if depots_list is None or len(depots_list) == 0:
            raise Exception("Depots list could not be loaded or is empty.")

        # Create model inputs dataframe
        print("\nCreating model inputs...")
        model_inputs = create_inputs_dataframe(orders_df, service_times_df, stop_charges_df, time_windows_df, parameters_df, depots_list)

        print("\n" + "="*50)
        print("MODEL INPUTS READY")
        print("="*50)
        print(f"Model inputs shape: {model_inputs.shape}")
        print(f"Parameters shape: {parameters_df.shape}")
        print(f"Distances shape: {distances_df.shape}")
        print("\nModel Inputs DataFrame:")
        print(model_inputs)

        # Initialize and run ACO solver
        print("\nInitializing ACO solver...")
        solver = CapacitatedTimeWindowACO(
            model_inputs=model_inputs,
            model_parameters=parameters_df,
            distances_df=distances_df,
            depots=depots_list,
            orders_df=orders_df,
            late_penalty=late_penalty
        )

        # Run optimization
        solution = solver.run()

        # Print solution
        solver.print_solution(solution)

        # Create results dataframe
        results_df = solver.create_results_dataframe(solution)
        print("\nResults DataFrame:")
        print(results_df)
        
        # Save results to CSV
        # Get timestamp for filename
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        
        # Create output directory path
        output_dir = os.path.join(root_dir, "results", "Execution_Results")
        os.makedirs(output_dir, exist_ok=True)
        
        # Create filename
        output_filename = f"calculationResults_{timestamp}.csv"
        output_path = os.path.join(output_dir, output_filename)
        
        # Save to CSV
        results_df.to_csv(output_path, index=False)
        
        print(f"\nResults saved to: {output_path}")

        return True

    except Exception as e:
        print(f"ERROR in run_optimization: {e}")
        traceback.print_exc()
        return False

def Tune_Model():
    """Run the ACO parameter fine-tuning process"""
    try:
        # Get the path to Interface.xlsm
        current_dir = os.path.dirname(__file__)
        root_dir = os.path.dirname(current_dir)
        excel_file_path = os.path.join(root_dir, "Interface.xlsm")

        print(f"Looking for Excel file at: {excel_file_path}")

        # Check if file exists
        if not os.path.exists(excel_file_path):
            raise FileNotFoundError(f"Interface.xlsm not found at: {excel_file_path}")

        # Setup parameter grid and get exact model cost
        print("\nStarting parameter grid setup...")
        param_grid, exact_model_cost = setup_parameter_grid()
        
        # Generate all parameter combinations
        combinations_df = generate_parameter_combinations(param_grid)
        
        # Load data needed for optimization
        print("\nLoading input data for optimization...")
        orders_df = read_orders_from_excel(excel_file_path)
        service_times_df = read_service_times_from_excel(excel_file_path)
        stop_charges_df = read_stop_charges_from_excel(excel_file_path)
        time_windows_df = read_time_windows_from_excel(excel_file_path)
        parameters_df = read_parameters_model(excel_file_path)
        distances_df = read_OD_Pairs(excel_file_path)
        depots_list = read_depots_list(excel_file_path)

        # Check if all dataframes loaded successfully
        if orders_df is None or service_times_df is None or stop_charges_df is None or time_windows_df is None:
            raise Exception("One or more input dataframes could not be loaded.")
        if parameters_df is None or distances_df is None:
            raise Exception("Parameters or distances dataframe could not be loaded.")
        if depots_list is None or len(depots_list) == 0:
            raise Exception("Depots list could not be loaded or is empty.")

        # Create model inputs dataframe
        print("\nCreating model inputs...")
        model_inputs = create_inputs_dataframe(orders_df, service_times_df, stop_charges_df, time_windows_df, parameters_df, depots_list)
        
        # Run parameter tuning
        results_df = run_parameter_tuning(
            combinations_df=combinations_df,
            exact_model_cost=exact_model_cost,
            model_inputs=model_inputs,
            distances_df=distances_df,
            base_parameters_df=parameters_df,
            depots=depots_list,
            orders_df=orders_df
        )
        
        # Display final results
        print("\n" + "="*70)
        print("FINAL RESULTS")
        print("="*70)
        print("\nAll results:")
        print(results_df)
        print("\nBest parameter combination:")
        print(results_df.iloc[0])
        print("="*70 + "\n")
        
        return True
        
    except Exception as e:
        print(f"ERROR in Tune_Model: {e}")
        traceback.print_exc()
        return False

def test_multi_depot_changes():
    """Test function to verify multi-depot implementation changes"""
    try:
        # Get the path to Interface.xlsm
        current_dir = os.path.dirname(__file__)
        root_dir = os.path.dirname(current_dir)
        excel_file_path = os.path.join(root_dir, "Interface.xlsm")

        print("\n" + "="*70)
        print("TESTING MULTI-DEPOT IMPLEMENTATION CHANGES")
        print("="*70)

        # Read all necessary data
        print("\n[1/4] Reading input data...")
        orders_df = read_orders_from_excel(excel_file_path)
        service_times_df = read_service_times_from_excel(excel_file_path)
        stop_charges_df = read_stop_charges_from_excel(excel_file_path)
        time_windows_df = read_time_windows_from_excel(excel_file_path)
        parameters_df = read_parameters_model(excel_file_path)
        distances_df = read_OD_Pairs(excel_file_path)
        depots_list = read_depots_list(excel_file_path)

        # Check data loaded
        if (orders_df is None or service_times_df is None or stop_charges_df is None or 
            time_windows_df is None or parameters_df is None or distances_df is None or 
            depots_list is None):
            raise Exception("Failed to load required data")

        print(f"\n✓ Depots list loaded: {depots_list}")
        print(f"✓ Number of depots: {len(depots_list)}")

        # Create model inputs
        print("\n[2/4] Creating model inputs with multiple depots...")
        model_inputs = create_inputs_dataframe(orders_df, service_times_df, stop_charges_df, time_windows_df, parameters_df, depots_list)
        
        print(f"\n✓ Model inputs shape: {model_inputs.shape}")
        print(f"✓ Columns in model_inputs: {list(model_inputs.columns)}")
        print(f"\n✓ First {len(depots_list)} rows (depot rows):")
        print(model_inputs.head(len(depots_list)))
        
        # Check OrigCityStateZip column
        if 'OrigCityStateZip' in model_inputs.columns:
            print(f"\n✓ OrigCityStateZip column present")
            print(f"✓ Unique origin depots in data: {model_inputs['OrigCityStateZip'].dropna().unique().tolist()}")
        
        # Initialize solver to test network building
        print("\n[3/4] Testing network building with multiple depots...")
        from src.OptimizationAlgorithm_NEW import CapacitatedTimeWindowACO
        
        solver = CapacitatedTimeWindowACO(
            model_inputs=model_inputs,
            model_parameters=parameters_df,
            distances_df=distances_df,
            depots=depots_list
        )
        
        # Verify multi-depot structure
        print("\n[4/4] Verifying multi-depot data structures...")
        print(f"\n✓ solver.depots: {solver.depots}")
        print(f"✓ solver.depot_indices: {solver.depot_indices}")
        print(f"✓ solver.locations[:5]: {solver.locations[:5]}")
        print(f"✓ Number of locations: {solver.n_locations}")
        print(f"✓ Number of customers: {len(solver.customers)}")
        
        # Check vehicles per depot
        if hasattr(solver, 'vehicles_per_depot'):
            print(f"\n✓ vehicles_per_depot structure created")
            print(f"✓ Total vehicles: {solver.n_vehicles}")
            for depot in solver.depots:
                vehicles = solver.vehicles_per_depot.get(depot, 0)
                demand = solver.depot_demands.get(depot, 0)
                print(f"  - Depot '{depot}': {vehicles} vehicles, {demand:,.0f} lbs demand")
        else:
            print(f"\n⚠ WARNING: vehicles_per_depot structure NOT found!")
        
        # Check orders_by_depot
        if hasattr(solver, 'orders_by_depot'):
            print(f"\n✓ orders_by_depot structure created")
            for depot in solver.depots:
                depot_orders = solver.orders_by_depot.get(depot, [])
                print(f"\n  - Depot '{depot}': {len(depot_orders)} orders")
                if len(depot_orders) > 0:
                    # Show first 3 orders for this depot
                    print(f"    First {min(3, len(depot_orders))} orders:")
                    for i, order in enumerate(depot_orders[:3]):
                        print(f"      Order {i+1}:")
                        print(f"        - id: {order.get('id')}")
                        print(f"        - internal_id: {order.get('internal_id')}")
                        print(f"        - location: {order.get('location')}")
                        print(f"        - location_idx: {order.get('location_idx')}")
                        print(f"        - weight: {order.get('weight'):.2f} lbs")
                        print(f"        - origin_depot: {order.get('origin_depot')}")
                        print(f"        - origin_depot_idx: {order.get('origin_depot_idx')}")
                    
                    # Verify all orders have the correct origin depot
                    incorrect_depot = [o for o in depot_orders if o.get('origin_depot') != depot]
                    if incorrect_depot:
                        print(f"    ⚠ WARNING: {len(incorrect_depot)} orders have incorrect origin depot!")
                    else:
                        print(f"    ✓ All {len(depot_orders)} orders correctly assigned to this depot")
        else:
            print(f"\n⚠ WARNING: orders_by_depot structure NOT found!")

        print("\n" + "="*70)
        print("MULTI-DEPOT IMPLEMENTATION TEST COMPLETE")
        print("="*70)
        
        return True

    except Exception as e:
        print(f"\nERROR in test_multi_depot_changes: {e}")
        traceback.print_exc()
        return False

def main():
    """Main program entry point"""
    try:
        print("Program initiated")
        
        # Start timing
        start_time = time.time()
        
        # Ask user for action
        print("\nWhat would you like to do?")
        print("1. Run optimization")
        print("2. Tune model parameters")
        print("3. Create and Display Route Map")
        choice = input("Enter your choice (1, 2, or 3): ")
        
        success = False
        if choice == '1':
            success = run_optimization()
        elif choice == '2':
            success = Tune_Model()
        elif choice == '3':
            # Use visualization module functions to avoid hard import failures
            if not hasattr(viz, 'get_unique_locations_from_excel'):
                print("ERROR: visualization.get_unique_locations_from_excel not found")
            else:
                locations_df, file_path, success_loc = viz.get_unique_locations_from_excel()
                if success_loc:
                    # New dual-map flow: read Results and RSL_Routing and render side-by-side
                    if not hasattr(viz, 'read_sheet'):
                        print("ERROR: visualization.read_sheet not found")
                    elif not hasattr(viz, 'join_locations_and_results'):
                        print("ERROR: visualization.join_locations_and_results not found")
                    elif not hasattr(viz, 'create_dual_route_map'):
                        print("ERROR: visualization.create_dual_route_map not found")
                    else:
                        results_df, ok_results = viz.read_sheet(file_path, "Results")
                        routing_df, ok_routing = viz.read_sheet(file_path, "RSL_Routing")

                        if ok_results and ok_routing:
                            merged_results, ok_mr = viz.join_locations_and_results(locations_df, results_df)
                            merged_routing, ok_rt = viz.join_locations_and_results(locations_df, routing_df)

                            if ok_mr and ok_rt:
                                success = viz.create_dual_route_map(merged_results, merged_routing)
                        else:
                            print("ERROR: Could not read one or both sheets (Results, RSL_Routing)")
        else:
            print("Invalid choice. Exiting.")
            success = False

        # End timing
        end_time = time.time()
        elapsed_time = end_time - start_time

        # Final status message
        print("\n" + "="*70)
        if success:
            print("Program completed successfully")
        else:
            print("Program completed with errors")
        print(f"Total execution time: {elapsed_time:.2f} seconds ({elapsed_time/60:.2f} minutes)")
        print("="*70 + "\n")
        
        return 0 if success else 1

    except Exception as e:
        print(f"ERROR: Program execution failed!")
        print(f"Error type: {type(e).__name__}")
        print(f"Error message: {str(e)}")
        print("\nTraceback:")
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)