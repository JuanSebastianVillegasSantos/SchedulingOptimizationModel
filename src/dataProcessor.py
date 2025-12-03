"""
Data Processor for Scheduling Optimization Program
"""

import pandas as pd
import os
import sys

######## Function Definitions #######
def read_orders_from_excel(file_path):
    """
    Read the Orders tab from Interface.xlsm and return as DataFrame
    Works even when the Excel file is open
    """
    try:
        # Check if file exists
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Excel file not found: {file_path}")
        
        # Try to read the Excel file with openpyxl engine (works with open files)
        print(f"Reading Orders tab from: {file_path}")
        
        # Read the specific 'Orders' sheet
        orders_df = pd.read_excel(
            file_path, 
            sheet_name='Orders',
            engine='openpyxl'  # This engine can handle open files better
        )
        
        print(f"Successfully read {len(orders_df)} orders from Excel file")
        return orders_df
        
    except Exception as e:
        raise Exception(f"Failed to read orders from Excel file: {str(e)}")

def read_service_times_from_excel(file_path):
    """
    Read the ServiceTimes tab from Interface.xlsm and return as DataFrame
    Works even when the Excel file is open
    """
    try:
        # Check if file exists
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Excel file not found: {file_path}")
        
        # Try to read the Excel file with openpyxl engine (works with open files)
        print(f"Reading ServiceTimes tab from: {file_path}")

        # Read the specific 'ServiceTimes' sheet
        service_times_df = pd.read_excel(
            file_path,
            sheet_name='ServiceTimes',
            engine='openpyxl'  # This engine can handle open files better
        )
        
        # Convert ServiceTimes column to numeric, replacing non-numeric with default
        if 'ServiceTimes' in service_times_df.columns:
            service_times_df['ServiceTimes'] = pd.to_numeric(
                service_times_df['ServiceTimes'], 
                errors='coerce'
            ).fillna(1.0)  # Default to 1 hour if invalid

        print(f"Successfully read {len(service_times_df)} service times from Excel file")
        return service_times_df
        
    except Exception as e:
        raise Exception(f"Failed to read service times from Excel file: {str(e)}")

def read_stop_charges_from_excel(file_path):
    """
    Read the StopCharges tab from Interface.xlsm and return as DataFrame
    Works even when the Excel file is open
    """
    try:
        # Check if file exists
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Excel file not found: {file_path}")
        
        # Try to read the Excel file with openpyxl engine (works with open files)
        print(f"Reading StopCharges tab from: {file_path}")

        # Read the specific 'StopCharges' sheet
        stop_charges_df = pd.read_excel(
            file_path,
            sheet_name='StopCharges',
            engine='openpyxl'  # This engine can handle open files better
        )
        
        # Convert Stop Charge column to numeric, replacing non-numeric with default
        if 'Stop Charge' in stop_charges_df.columns:
            stop_charges_df['Stop Charge'] = pd.to_numeric(
                stop_charges_df['Stop Charge'], 
                errors='coerce'
            ).fillna(0.0)  # Default to $0 if invalid

        print(f"Successfully read {len(stop_charges_df)} stop charges from Excel file")
        return stop_charges_df
        
    except Exception as e:
        raise Exception(f"Failed to read stop charges from Excel file: {str(e)}")

def read_time_windows_from_excel(file_path):
    """
    Read the TimeWindows tab from Interface.xlsm and return as DataFrame
    Works even when the Excel file is open
    """
    try:
        # Check if file exists
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Excel file not found: {file_path}")
        
        # Try to read the Excel file with openpyxl engine (works with open files)
        print(f"Reading TimeWindows tab from: {file_path}")

        # Read the specific 'TimeWindows' sheet
        time_windows_df = pd.read_excel(
            file_path,
            sheet_name='TimeWindows',
            engine='openpyxl'  # This engine can handle open files better
        )
        
        # Convert time window columns to numeric, replacing non-numeric with defaults
        if 'a' in time_windows_df.columns:
            time_windows_df['a'] = pd.to_numeric(
                time_windows_df['a'], 
                errors='coerce'
            ).fillna(0.0)  # Default to 0 (midnight) if invalid
        
        if 'b' in time_windows_df.columns:
            time_windows_df['b'] = pd.to_numeric(
                time_windows_df['b'], 
                errors='coerce'
            ).fillna(24.0)  # Default to 24 (end of day) if invalid

        print(f"Successfully read {len(time_windows_df)} time windows from Excel file")
        return time_windows_df
        
    except Exception as e:
        raise Exception(f"Failed to read time windows from Excel file: {str(e)}")
    
def create_demands_list(orders_df):
    """
    Aggregate orders by destination to create a demands list.
    
    Groups orders by DestCityStateZip and calculates total demand metrics
    (weight, handling units, pieces) for each destination.
    
    Args:
        orders_df: DataFrame with order information
        
    Returns:
        DataFrame with aggregated demands by destination
    """
    try:
        # Group by destination and aggregate demand metrics
        demands_df = orders_df.groupby('DestCityStateZip').agg({
            'CityNameDest': 'first',
            'StateCodeDest': 'first',
            'PostalCodeDest': 'first',
            'LatitudeDest': 'first',
            'LongitudeDest': 'first',
            'Wt_GrossTot': 'sum',
            'HandlingUnitCountTot': 'sum',
            'PieceCountTot': 'sum'
        }).reset_index()
        
        # Rename columns to match expected output format
        demands_df.rename(columns={
            'Wt_GrossTot': 'TotalDemandWeight',
            'HandlingUnitCountTot': 'TotalDemandHandlingUnits',
            'PieceCountTot': 'TotalDemandPieces'
        }, inplace=True)
        
        print(f"Created demands list with {len(demands_df)} unique destinations")
        return demands_df
        
    except Exception as e:
        raise Exception(f"Failed to create demands list: {str(e)}")
    
def create_inputs_dataframe(orders_df, service_times_df, stop_charges_df, time_windows_df, parameters_df, depots_list):
    """
    Combine all input data into a single DataFrame for optimization model.
    
    Merges demands list with service times, stop charges, and time windows.
    Includes depot rows for each depot with appropriate values.
    
    Args:
        orders_df: DataFrame with order information
        service_times_df: DataFrame with service times
        stop_charges_df: DataFrame with stop charges
        time_windows_df: DataFrame with time windows
        parameters_df: DataFrame with model parameters
        depots_list: List of depot locations
        
    Returns:
        DataFrame with combined input data for optimization, including all depot rows and per-destination order ids
    """
    try:
        # Create demands list from orders
        demands_df = create_demands_list(orders_df)

        # Merge service times
        inputs_df = demands_df.merge(
            service_times_df,
            on='DestCityStateZip',
            how='left'
        )
        
        # Merge stop charges
        inputs_df = inputs_df.merge(
            stop_charges_df,
            on='DestCityStateZip',
            how='left'
        )
        
        # Merge time windows
        inputs_df = inputs_df.merge(
            time_windows_df,
            on='DestCityStateZip',
            how='left'
        )
        
        # Identify which order ids contribute to each destination
        order_ids_df = (
            orders_df.groupby('DestCityStateZip')['OrderId']
            .apply(lambda ids: ids.dropna().unique().tolist())
            .reset_index(name='OrderIds')
        )
        inputs_df = inputs_df.merge(order_ids_df, on='DestCityStateZip', how='left')
        
        # Identify origin depot for each destination (group by destination to get origin)
        order_ids_orig_df = (
            orders_df.groupby('DestCityStateZip')['OrigCityStateZip']
            .first()  # Get the origin depot for this destination
            .reset_index(name='OrigCityStateZip')
        )
        inputs_df = inputs_df.merge(order_ids_orig_df, on='DestCityStateZip', how='left')
        
        # Add depot rows for each depot
        # Calculate max time window
        max_b = inputs_df['b'].max() if 'b' in inputs_df.columns and not inputs_df['b'].isna().all() else 24
        max_time_window = max_b * 100
        
        depot_rows = []
        for depot_location in depots_list:
            # Default earliest depot start time
            min_a = 0.0

            # If orders have an early pickup datetime column, compute the
            # minimum (earliest) value for orders originating from this depot
            if depot_location and 'DateTimeUtc_EarlyPickup' in orders_df.columns:
                # Helper to convert various datetime representations to Excel serial date
                def convert_to_excel_date(val):
                    if pd.isna(val):
                        return None
                    # pandas Timestamp
                    if isinstance(val, (pd.Timestamp, pd._libs.tslibs.timestamps.Timestamp)):
                        return (val - pd.Timestamp('1899-12-30')).total_seconds() / 86400
                    # Numeric already (Excel serial or float)
                    if isinstance(val, (float, int)):
                        try:
                            return float(val)
                        except:
                            return None
                    # Try parsing
                    try:
                        dt = pd.to_datetime(val)
                        return (dt - pd.Timestamp('1899-12-30')).total_seconds() / 86400
                    except:
                        return None

                # Filter orders for this depot's origin if the column exists
                try:
                    depot_orders_series = orders_df.loc[orders_df['OrigCityStateZip'] == depot_location, 'DateTimeUtc_EarlyPickup']
                except Exception:
                    depot_orders_series = orders_df['DateTimeUtc_EarlyPickup']

                converted_dates = depot_orders_series.apply(convert_to_excel_date)
                min_early_pickup = converted_dates.min()
                if pd.notna(min_early_pickup):
                    min_a = float(min_early_pickup)

            depot_row = pd.DataFrame([{
                'DestCityStateZip': depot_location,
                'CityNameDest': None,
                'StateCodeDest': None,
                'PostalCodeDest': None,
                'LatitudeDest': None,
                'LongitudeDest': None,
                'TotalDemandWeight': 0,
                'TotalDemandHandlingUnits': 0,
                'TotalDemandPieces': 0,
                'ServiceTimes': 0,
                'Stop Charge': 0,
                'a': min_a,
                'b': max_time_window,
                'OrderIds': [],
                'OrigCityStateZip': depot_location  # Depot's origin is itself
            }])
            depot_rows.append(depot_row)
        
        # Concatenate all depot rows at the beginning
        if depot_rows:
            all_depot_rows = pd.concat(depot_rows, ignore_index=True)
            inputs_df = pd.concat([all_depot_rows, inputs_df], ignore_index=True)
        
        print(f"Created inputs dataframe with {len(inputs_df)} rows (including {len(depots_list)} depot(s))")
        return inputs_df
        
    except Exception as e:
        raise Exception(f"Failed to create inputs dataframe: {str(e)}")
    
def read_parameters_model(file_path):
    """
    Read model parameters from a specified Excel file.
    Excludes the last row from the parameters.
    
    Args:
        file_path: Path to the Excel file containing parameters
        
    Returns:
        DataFrame with model parameters (excluding last row)
    """
    try:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Excel file not found: {file_path}")
        
        print(f"Reading Parameters tab from: {file_path}")
        
        parameters_df = pd.read_excel(
            file_path,
            sheet_name='Parameters',
            engine='openpyxl'
        )
        
        # Exclude the last row
        if len(parameters_df) > 0:
            parameters_df = parameters_df.iloc[:-1]
        
        # Remove blank columns
        parameters_df = parameters_df.dropna(axis=1, how='all')
        
        print(f"Successfully read {len(parameters_df)} parameters from Excel file (excluding last row)")
        return parameters_df
        
    except Exception as e:
        raise Exception(f"Failed to read model parameters from Excel file: {str(e)}")

def read_depots_list(file_path):
    """
    Read the list of depots from the last row of the Parameters tab.
    
    Args:
        file_path: Path to the Excel file containing parameters
        
    Returns:
        List of depot locations (non-null values from the last row)
    """
    try:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Excel file not found: {file_path}")
        
        print(f"Reading depots from Parameters tab in: {file_path}")
        
        parameters_df = pd.read_excel(
            file_path,
            sheet_name='Parameters',
            engine='openpyxl'
        )
        
        # Get the last row
        if len(parameters_df) == 0:
            raise ValueError("Parameters sheet is empty")
        
        last_row = parameters_df.iloc[-1]
        
        # Extract non-null values from the last row
        depots_list = [value for value in last_row if pd.notna(value)][1:]
        
        print(f"Successfully read {len(depots_list)} depots from Excel file")
        return depots_list
        
    except Exception as e:
        raise Exception(f"Failed to read depots list from Excel file: {str(e)}")

def read_late_penalty_from_excel(file_path):
    """
    Read the Late_Penalty value from the Parameters tab in Interface.xlsm.
    
    Args:
        file_path: Path to the Excel file.
        
    Returns:
        The value of Late_Penalty, or a default of 100.0 if not found.
    """
    try:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Excel file not found: {file_path}")
        
        print(f"Reading Late_Penalty from Parameters tab in: {file_path}")
        
        parameters_df = pd.read_excel(
            file_path,
            sheet_name='Parameters',
            engine='openpyxl'
        )
        
        # Find the 'Late_Penalty' parameter and return its value
        penalty_row = parameters_df[parameters_df['Parameter'] == 'Late_Penalty']
        if not penalty_row.empty:
            penalty_value = pd.to_numeric(penalty_row['Value'].iloc[0], errors='coerce')
            if pd.notna(penalty_value):
                print(f"Found Late_Penalty: {penalty_value}")
                return penalty_value
        
        print("Late_Penalty not found or invalid in Parameters tab, using default value of 100.0")
        return 100.0  # Default value
        
    except Exception as e:
        print(f"Failed to read Late_Penalty from Excel file, using default value of 100.0. Error: {str(e)}")
        return 100.0

def read_OD_Pairs(file_path):
    """
    Read Origin-Destination pairs from a specified Excel file.
    
    Args:
        file_path: Path to the Excel file containing OD pairs
    """
    try:
        # Check if file exists
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Excel file not found: {file_path}")
        
        # Try to read the Excel file with openpyxl engine (works with open files)
        print(f"Reading distances tab from: {file_path}")

        # Read the specific 'distances' sheet
        distances_df = pd.read_excel(
            file_path,
            sheet_name='distances',
            engine='openpyxl'  # This engine can handle open files better
        )

        print(f"Successfully read {len(distances_df)} distances from Excel file")
        return distances_df
        
    except Exception as e:
        raise Exception(f"Failed to read distances from Excel file: {str(e)}")