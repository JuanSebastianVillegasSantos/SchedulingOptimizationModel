import pandas as pd
import folium
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

def ask_sheet_selection(sheet_names):
    """
    Opens a simple dialog to let the user select a sheet from the list.
    """
    if not sheet_names:
        return None
        
    dialog = tk.Toplevel()
    dialog.title("Select Sheet")
    dialog.geometry("300x150")
    # Ensure dialog is on top
    dialog.attributes('-topmost', True)
    
    # Center on screen
    screen_width = dialog.winfo_screenwidth()
    screen_height = dialog.winfo_screenheight()
    x = (screen_width - 300) // 2
    y = (screen_height - 150) // 2
    dialog.geometry(f"300x150+{x}+{y}")

    tk.Label(dialog, text="Select the sheet to use:").pack(padx=10, pady=10)
    
    # Ensure sheet names are strings
    sheet_names = [str(s) for s in sheet_names]
    
    selected_sheet = tk.StringVar(dialog)
    selected_sheet.set(sheet_names[0])
    
    # Dropdown menu
    option_menu = tk.OptionMenu(dialog, selected_sheet, *sheet_names)
    option_menu.pack(padx=10, pady=5, fill=tk.X)
    
    result = {"sheet": None}
    
    def on_ok():
        result["sheet"] = selected_sheet.get()
        dialog.destroy()
        
    def on_close():
        result["sheet"] = None
        dialog.destroy()
        
    tk.Button(dialog, text="OK", command=on_ok).pack(pady=10)
    
    dialog.protocol("WM_DELETE_WINDOW", on_close)
    
    # Ensure dialog is visible and on top even if parent is hidden
    dialog.lift()
    dialog.attributes('-topmost', True)
    dialog.grab_set()
    dialog.focus_force()
    
    # Wait for the dialog to close
    dialog.wait_window(dialog)
    
    return result["sheet"]

def create_bubble_map():
    # Create a root window and hide it
    root = tk.Tk()
    root.withdraw()

    print("Please select an Excel file...")
    # 1. Select Excel file
    file_path = filedialog.askopenfilename(
        title="Select Excel File",
        filetypes=[("Excel files", "*.xlsx *.xls")]
    )

    if not file_path:
        print("No file selected.")
        root.destroy()
        return

    print(f"File selected: {file_path}")

    try:
        print("Reading Excel file structure...")
        # Read Excel file to get sheet names
        xls = pd.ExcelFile(file_path)
        sheet_names = xls.sheet_names
        
        # 2. Select Sheet
        if len(sheet_names) == 1:
            sheet_name = sheet_names[0]
        else:
            print(f"File has {len(sheet_names)} sheets. Prompting for selection...")
            # Pass sheet_names directly, create Toplevel without parent argument 
            # (it defaults to root, which exists)
            sheet_name = ask_sheet_selection(sheet_names)
            
        if not sheet_name:
            print("No sheet selected.")
            root.destroy()
            return

        print(f"Loading data from sheet: {sheet_name}")
        # Read data
        df = pd.read_excel(file_path, sheet_name=sheet_name)
        
        # Normalize column names to lower case for search
        df.columns = [str(c).strip().lower() for c in df.columns]
        
        if 'latitude' not in df.columns or 'longitude' not in df.columns:
            messagebox.showerror("Error", f"Selected sheet '{sheet_name}' must contain 'latitude' and 'longitude' columns.\nFound columns: {list(df.columns)}")
            return

        # Drop rows with missing coordinates
        df = df.dropna(subset=['latitude', 'longitude'])

        if df.empty:
            messagebox.showerror("Error", "The selected sheet contains no valid data with latitude and longitude.")
            return

        # 3. Create Map
        # Center map on the mean of coordinates
        center_lat = df['latitude'].mean()
        center_lon = df['longitude'].mean()
        m = folium.Map(location=[center_lat, center_lon], zoom_start=10, control_scale=True)
        
        # Inject custom CSS to move the scale control away from the bottom-left margin
        # The generic leaflet-bottom class affects all bottom controls, but we can target the scale specifically if needed.
        # Often scale is in .leaflet-bottom.leaflet-left
        custom_css = """
        <style>
            .leaflet-control-scale {
                margin-bottom: 40px !important;
                margin-left: 40px !important;
            }
        </style>
        """
        m.get_root().html.add_child(folium.Element(custom_css))

        # Add points
        for idx, row in df.iterrows():
            folium.CircleMarker(
                location=[row['latitude'], row['longitude']],
                radius=8,
                popup=f"Row: {idx}",
                color='blue',
                fill=True,
                fill_color='blue',
                fill_opacity=0.6
            ).add_to(m)

        print("Please select where to save the map...")
        # 4. Save Map
        # Deiconify root or ensure dialog has parent
        # However, save dialogs usually have no issue.
        # Let's ensure root is still valid
        
        save_path = filedialog.asksaveasfilename(
            title="Save Map As",
            defaultextension=".html",
            filetypes=[("HTML files", "*.html")]
        )

        if save_path:
            m.save(save_path)
            messagebox.showinfo("Success", f"Map saved successfully to:\n{save_path}")
            print(f"Map saved to {save_path}")
        else:
            print("Save cancelled.")

    except Exception as e:
        messagebox.showerror("Error", f"An error occurred:\n{str(e)}")
        print(f"Error: {e}")
    finally:
        # Check if root exists and destroy
        try:
            root.destroy()
        except:
            pass

if __name__ == "__main__":
    create_bubble_map()
