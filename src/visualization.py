import pandas as pd
import tkinter as tk
from tkinter import filedialog
import folium # type: ignore
from folium.plugins import TagFilterButton, DualMap # type: ignore
import os
import webbrowser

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

def read_sheet(file_path: str, sheet_name: str):
    """Generic helper to read a sheet and report basic info."""
    if not file_path:
        print(f"No file path provided to read '{sheet_name}' sheet.")
        return pd.DataFrame(), False

    print(f"\nReading '{sheet_name}' sheet from: {file_path}")

    try:
        df = pd.read_excel(file_path, sheet_name=sheet_name, engine='openpyxl')
        print(f"\n--- {sheet_name} Sheet Data ---")
        print(df)
        print(f"\nFound {len(df)} rows in the '{sheet_name}' sheet.")
        return df, True
    except FileNotFoundError:
        print(f"Error: The file '{file_path}' was not found.")
        return pd.DataFrame(), False
    except ValueError as e:
        if f"Worksheet named '{sheet_name}' not found" in str(e):
            print(f"Error: A sheet named '{sheet_name}' was not found in the selected Excel file.")
        else:
            print(f"An unexpected error occurred: {e}")
        return pd.DataFrame(), False
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return pd.DataFrame(), False

def join_locations_and_results(unique_locations_df, results_df):
    """
    Performs a left join on the results_df with the unique_locations_df to add
    latitude and longitude information to each result location.

    Args:
        unique_locations_df (pd.DataFrame): DataFrame with unique locations and coordinates.
        results_df (pd.DataFrame): DataFrame with results data.

    Returns:
        (pd.DataFrame, bool): A tuple containing the merged DataFrame and a success flag.
    """
    if unique_locations_df.empty or results_df.empty:
        print("One or both DataFrames are empty. Cannot perform join.")
        return pd.DataFrame(), False

    print("\nJoining location coordinates with results data...")

    try:
        # Perform the left join. Note the case difference in the key columns.
        merged_df = pd.merge(
            results_df,
            unique_locations_df,
            left_on='location',
            right_on='Location',
            how='left'
        )

        # Drop the redundant 'Location' column from the join
        if 'Location' in merged_df.columns:
            merged_df.drop(columns=['Location'], inplace=True)

        print("\n--- Merged Results with Coordinates ---")
        print(merged_df)
        print(f"\nMerged DataFrame has {len(merged_df)} rows.")
        
        # Check for any locations that did not get a coordinate match
        unmatched_rows = merged_df[merged_df['Latitude'].isnull()]
        if not unmatched_rows.empty:
            print(f"\nWarning: {len(unmatched_rows)} rows in the results did not have a matching location.")
            print("Unmatched locations:")
            print(unmatched_rows['location'].unique())

        return merged_df, True

    except KeyError as e:
        print(f"Error during join: A required column is missing. Details: {e}")
        return pd.DataFrame(), False
    except Exception as e:
        print(f"An unexpected error occurred during the join: {e}")
        return pd.DataFrame(), False

def _add_routes_to_map(map_obj, map_df):
    """Add routes, stops, and tag filters to a Folium map instance."""
    if map_df.empty or 'Latitude' not in map_df.columns or 'Longitude' not in map_df.columns:
        print("DataFrame is empty or missing coordinate columns. Cannot create map layer.")
        return False

    # Drop any rows that don't have coordinates
    map_df = map_df.dropna(subset=['Latitude', 'Longitude'])
    if map_df.empty:
        print("No data with valid coordinates available to map.")
        return False

    # Validate required columns for filtering
    if 'depot' not in map_df.columns:
        print("Error: 'depot' column not found in the DataFrame. Cannot filter by depot.")
        return False
    if 'vehicle_id' not in map_df.columns:
        print("Error: 'vehicle_id' column not found in the DataFrame. Cannot filter by vehicle.")
        return False

    # High-contrast palette to avoid barely visible lines
    colors = [
        '#1f77b4', '#d62728', '#2ca02c', '#9467bd', '#ff7f0e', '#8c564b',
        '#e377c2', '#7f7f7f', '#bcbd22', '#17becf', '#393b79', '#637939',
        '#8c6d31', '#843c39', '#7b4173', '#5254a3', '#6b6ecf', '#9c9ede'
    ]

    vehicle_ids = map_df['vehicle_id'].unique()

    # Build tag lists for TagFilterButton
    unique_depots = sorted(map_df['depot'].astype(str).unique().tolist())
    unique_vehicles = sorted(map_df['vehicle_id'].astype(str).unique().tolist())

    # Create FeatureGroups for each vehicle route with tags
    for i, vehicle_id in enumerate(vehicle_ids):
        vehicle_route_df = map_df[map_df['vehicle_id'] == vehicle_id].sort_values(by='sequence')
        if vehicle_route_df.empty:
            continue

        route_depot = str(vehicle_route_df['depot'].iloc[0])
        route_color = colors[i % len(colors)]
        route_points = vehicle_route_df[['Latitude', 'Longitude']].values.tolist()

        # Tags for this route
        route_tags = [f"Depot: {route_depot}", f"Vehicle: {vehicle_id}"]

        # Route line with tags
        folium.PolyLine(
            route_points,
            color=route_color,
            weight=2.5,
            opacity=1,
            tags=route_tags
        ).add_to(map_obj)

        # Stop markers with tags
        for _, stop in vehicle_route_df.iterrows():
            popup_html = f"""
            <b>Depot:</b> {stop['depot']}<br>
            <b>Vehicle:</b> {stop['vehicle_id']}<br>
            <b>Sequence:</b> {stop['sequence']}<br>
            <b>Location:</b> {stop['location']}<br>
            <b>Orders:</b> {stop.get('orders', 'N/A')}
            """
            popup = folium.Popup(popup_html, max_width=300)

            radius = 6 if stop['sequence'] != 1 else 8
            fill_color = route_color if stop['sequence'] != 1 else 'black'

            folium.CircleMarker(
                location=[stop['Latitude'], stop['Longitude']],
                radius=radius,
                color=fill_color,
                fill=True,
                fill_opacity=0.9,
                popup=popup,
                tags=route_tags
            ).add_to(map_obj)

    # Add two separate TagFilterButton controls - one for depots, one for vehicles
    try:
        depot_tags = [f"Depot: {d}" for d in unique_depots]
        vehicle_tags = [f"Vehicle: {v}" for v in unique_vehicles]
        
        TagFilterButton(
            depot_tags,
            clear_text='Clear Depot Filter',
            filter_on_every_click=True
        ).add_to(map_obj)
        
        TagFilterButton(
            vehicle_tags,
            clear_text='Clear Vehicle Filter',
            filter_on_every_click=True
        ).add_to(map_obj)
    except Exception as e:
        print(f"Warning: Could not add TagFilterButton: {e}")

    return True

def create_dual_route_map(results_df, routing_df):
    """Create a dual (side-by-side) map for Results and RSL_Routing sheets."""
    if results_df.empty and routing_df.empty:
        print("Both input DataFrames are empty; nothing to plot.")
        return False

    combined = pd.concat([results_df, routing_df], ignore_index=True)
    if combined.empty or 'Latitude' not in combined.columns or 'Longitude' not in combined.columns:
        print("No valid coordinates available to plot.")
        return False
    combined = combined.dropna(subset=['Latitude', 'Longitude'])
    if combined.empty:
        print("No valid coordinates available to plot.")
        return False

    map_center = [combined['Latitude'].mean(), combined['Longitude'].mean()]
    dual_map = DualMap(location=map_center, zoom_start=5)

    if not results_df.empty:
        _add_routes_to_map(dual_map.m1, results_df)
    else:
        print("Results sheet is empty or missing; left map will be blank.")

    if not routing_df.empty:
        _add_routes_to_map(dual_map.m2, routing_df)
    else:
        print("RSL_Routing sheet is empty or missing; right map will be blank.")

    try:
        current_dir = os.path.dirname(__file__)
        root_dir = os.path.dirname(current_dir)
        output_dir = os.path.join(root_dir, "results", "Execution_Results")
        os.makedirs(output_dir, exist_ok=True)
        
        map_filename = "route_map_dual_results_vs_rsl_routing.html"
        map_path = os.path.join(output_dir, map_filename)
        
        dual_map.save(map_path)
        
        print(f"\n--- Dual Route Map Created ---")
        print("Left: Results sheet | Right: RSL_Routing sheet")
        print(f"Map saved successfully to: {map_path}")
        
        webbrowser.open(f'file://{os.path.realpath(map_path)}')
        
        return True
    except Exception as e:
        print(f"An error occurred while saving the dual map: {e}")
        return False

def create_route_map(merged_df):
    """Single map creator (legacy)."""
    if merged_df.empty or 'Latitude' not in merged_df.columns or 'Longitude' not in merged_df.columns:
        print("DataFrame is empty or missing coordinate columns. Cannot create map.")
        return False

    map_df = merged_df.dropna(subset=['Latitude', 'Longitude'])
    if map_df.empty:
        print("No data with valid coordinates available to map.")
        return False

    map_center = [map_df['Latitude'].mean(), map_df['Longitude'].mean()]
    route_map = folium.Map(location=map_center, zoom_start=5)

    _add_routes_to_map(route_map, map_df)

    try:
        current_dir = os.path.dirname(__file__)
        root_dir = os.path.dirname(current_dir)
        output_dir = os.path.join(root_dir, "results", "Execution_Results")
        os.makedirs(output_dir, exist_ok=True)
        
        map_filename = "route_map_with_tag_filters.html"
        map_path = os.path.join(output_dir, map_filename)
        
        route_map.save(map_path)
        
        print(f"\n--- Route Map Created ---")
        print(f"Map saved successfully to: {map_path}")
        
        webbrowser.open(f'file://{os.path.realpath(map_path)}')
        
        return True
    except Exception as e:
        print(f"An error occurred while saving the map: {e}")
        return False

if __name__ == "__main__":
    # This block will run when the script is executed directly
    unique_locations_df, file_path, success = get_unique_locations_from_excel()

    if success:
        # Read both sheets: Results (current) and RSL_Routing (comparison)
        results_df, _ = read_sheet(file_path, "Results")
        rsl_routing_df, _ = read_sheet(file_path, "RSL_Routing")

        merged_results_df, _ = join_locations_and_results(unique_locations_df, results_df)
        merged_rsl_df, _ = join_locations_and_results(unique_locations_df, rsl_routing_df)

        # Create dual map side-by-side
        create_dual_route_map(merged_results_df, merged_rsl_df)