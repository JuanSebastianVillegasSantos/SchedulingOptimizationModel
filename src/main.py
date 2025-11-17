"""
Main entry point for Scheduling Optimization Program
"""

####### Python Functions and Libraries #######
import sys
import traceback
import os

####### Module Imports #######

## dataProcessor module functions
from src.dataProcessor import read_orders_from_excel
from src.dataProcessor import read_service_times_from_excel
from src.dataProcessor import read_stop_charges_from_excel
from src.dataProcessor import read_time_windows_from_excel
from src.dataProcessor import create_demands_list
from src.dataProcessor import create_inputs_dataframe
from src.dataProcessor import read_parameters_model
from src.dataProcessor import read_OD_Pairs

## Optimization Algorithm
from src.OptimizationAlgorithm_NEW import CapacitatedTimeWindowACO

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

        if orders_df is None or service_times_df is None or stop_charges_df is None or time_windows_df is None:
            raise Exception("One or more input dataframes could not be loaded.")
        if parameters_df is None:
            raise Exception("Parameters dataframe could not be loaded.")

        inputs_df = create_inputs_dataframe(orders_df, service_times_df, stop_charges_df, time_windows_df, parameters_df)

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
        distances_df = read_OD_Pairs(excel_file_path)

        # Check if all dataframes loaded successfully
        if orders_df is None or service_times_df is None or stop_charges_df is None or time_windows_df is None:
            raise Exception("One or more input dataframes could not be loaded.")
        if parameters_df is None or distances_df is None:
            raise Exception("Parameters or distances dataframe could not be loaded.")

        # Create model inputs dataframe
        print("\nCreating model inputs...")
        model_inputs = create_inputs_dataframe(orders_df, service_times_df, stop_charges_df, time_windows_df, parameters_df)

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
            distances_df=distances_df
        )

        # Run optimization
        solution = solver.run()

        # Print solution
        solver.print_solution(solution)

        # Create results dataframe
        results_df = solver.create_results_dataframe(solution)
        print("\nResults DataFrame:")
        print(results_df)

        return True

    except Exception as e:
        print(f"ERROR in run_optimization: {e}")
        traceback.print_exc()
        return False

def main():
    """Main program entry point"""
    try:
        print("Program initiated")
        
        # main program logic here
        ## Execute the orders processing function
        #success = process_orders() and process_ServiceTimes() and process_stop_charges() and process_time_windows() and create_demands()
        #success = create_inputs_of_model() and process_parameters_model() and process_OD_Pairs() and process_orders()
        
        # Run optimization
        success = run_optimization()

        # Final status message
        if success:
            print("Program completed successfully")
            return 0
        else:
            print("Program completed with errors")
            return 1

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