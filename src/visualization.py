import pandas as pd
import tkinter as tk
from tkinter import filedialog

def get_unique_locations_from_excel():
    """
    Prompts the user to select an Excel file, reads the 'orders' sheet,
    and extracts unique locations with their latitude and longitude.

    Returns:
        (pandas.DataFrame, bool): A tuple containing the DataFrame and a success flag.
    """
    # 1. Prompt user to select a file
    root = tk.Tk()
    root.withdraw()  # Hide the main tkinter window
    file_path = filedialog.askopenfilename(
        title="Select an Excel file",
        filetypes=[("Excel Files", "*.xlsm *.xlsx")]
    )

    if not file_path:
        print("No file selected. Exiting.")
        return pd.DataFrame(), False

    print(f"Reading file: {file_path}")

    try:
        # 2. Read the "orders" sheet
        orders_df = pd.read_excel(file_path, sheet_name="Orders", engine='openpyxl')

        # 3. Process origin locations
        origin_locations = orders_df[["OrigCityStateZip", "LatitudeOrig", "LongitudeOrig"]].copy()
        origin_locations.rename(columns={
            "OrigCityStateZip": "Location",
            "LatitudeOrig": "Latitude",
            "LongitudeOrig": "Longitude"
        }, inplace=True)

        # 4. Process destination locations
        dest_locations = orders_df[["DestCityStateZip", "LatitudeDest", "LongitudeDest"]].copy()
        dest_locations.rename(columns={
            "DestCityStateZip": "Location",
            "LatitudeDest": "Latitude",
            "LongitudeDest": "Longitude"
        }, inplace=True)

        # 5. Combine and find unique locations
        all_locations = pd.concat([origin_locations, dest_locations], ignore_index=True)
        all_locations.dropna(subset=['Location'], inplace=True)
        unique_locations_df = all_locations.drop_duplicates(subset=['Location']).reset_index(drop=True)

        print("\n--- Unique Locations ---")
        print(unique_locations_df)
        print(f"\nFound {len(unique_locations_df)} unique locations.")

        return unique_locations_df, file_path, True

    except FileNotFoundError:
        print(f"Error: The file '{file_path}' was not found.")
        return pd.DataFrame(), False
    except ValueError as e:
        if "Worksheet named 'Orders' not found" in str(e):
            print("Error: A sheet named 'Orders' was not found in the selected Excel file.")
        else:
            print(f"An unexpected error occurred: {e}")
        return pd.DataFrame(), False
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return pd.DataFrame(), False

def read_results_sheet(file_path):
    """
    Reads the 'Results' sheet from a given Excel file path and prints the DataFrame.

    Args:
        file_path (str): The path to the Excel file.

    Returns:
        (pandas.DataFrame, bool): A tuple containing the DataFrame and a success flag.
    """
    if not file_path:
        print("No file path provided to read 'Results' sheet.")
        return pd.DataFrame(), False

    print(f"\nReading 'Results' sheet from: {file_path}")

    try:
        # Read the "Results" sheet
        results_df = pd.read_excel(file_path, sheet_name="Results", engine='openpyxl')

        print("\n--- Results Sheet Data ---")
        print(results_df)
        print(f"\nFound {len(results_df)} rows in the 'Results' sheet.")

        return results_df, True

    except FileNotFoundError:
        print(f"Error: The file '{file_path}' was not found.")
        return pd.DataFrame(), False
    except ValueError as e:
        if "Worksheet named 'Results' not found" in str(e):
            print("Error: A sheet named 'Results' was not found in the selected Excel file.")
        else:
            print(f"An unexpected error occurred: {e}")
        return pd.DataFrame(), False
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return pd.DataFrame(), False

if __name__ == "__main__":
    # This block will run when the script is executed directly
    unique_locations_df, file_path, success = get_unique_locations_from_excel()

    if success:
        # If the first function was successful, use the same file path
        # to read the 'Results' sheet.
        read_results_sheet(file_path)