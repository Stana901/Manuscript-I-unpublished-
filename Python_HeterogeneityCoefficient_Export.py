import pandas as pd

# --- Configuration ---
INPUT_EXCEL_FILE = r'M:/Gr_Wenger/Stana Burger/20250415_Experiment108_TCKellyMCF7/Quantification/32h/ExcelFiles/exp108_32HX_scene1_posCtrl_Intron.xlsx'
OUTPUT_EXCEL_FILE = r'M:/Gr_Wenger/Stana Burger/20250415_Experiment108_TCKellyMCF7/Quantification/32h/HeterogeneityGraph_POLR2A_Intron_32h.xlsx'

# Column names (ensure these exactly match your Excel file)
OBJECT_TYPE_COL = 'Object type'
CLASSIFICATION_COL = 'Classification'
AREA_COL = 'Subcellular cluster: Channel 2: Area'
INTENSITY_COL = 'Subcellular cluster: Channel 2: Mean channel intensity'
IMAGE_COL = 'Image' # For carrying over to the output
OBJECT_ID_COL = 'Object ID' # For carrying over to the output

# --- Main Script ---
try:
    # Read the original Excel file
    df_original = pd.read_excel(INPUT_EXCEL_FILE)
    print(f"Successfully read {INPUT_EXCEL_FILE}")
    print(f"Original data has {len(df_original)} rows.")

except FileNotFoundError:
    print(f"Error: The file '{INPUT_EXCEL_FILE}' was not found. Please check the path and filename.")
    exit()
except Exception as e:
    print(f"Error reading Excel file: {e}")
    exit()

# 1. Identify rows where "ObjectType Name" is "Detection"
df_detections = df_original[df_original[OBJECT_TYPE_COL] == 'Detection'].copy() # Use .copy() to avoid SettingWithCopyWarning
print(f"Found {len(df_detections)} rows with '{OBJECT_TYPE_COL}' as 'Detection'.")

# 2. From these "Detection" rows, filter for "Ch1 Inside Nucleus" or "Ch1 Outside Nucleus"
target_classifications = ['Inside Nucleus', 'Outside Nucleus']
df_ch1_detections = df_detections[df_detections[CLASSIFICATION_COL].isin(target_classifications)].copy()
print(f"Found {len(df_ch1_detections)} 'Detection' rows with classifications: {target_classifications}.")

# 3. Calculate "Volume Allocation"
# Ensure the columns for calculation are numeric, coercing errors to NaN
df_ch1_detections[AREA_COL] = pd.to_numeric(df_ch1_detections[AREA_COL], errors='coerce')
df_ch1_detections[INTENSITY_COL] = pd.to_numeric(df_ch1_detections[INTENSITY_COL], errors='coerce')

df_ch1_detections['Volume Allocation'] = df_ch1_detections[AREA_COL] * df_ch1_detections[INTENSITY_COL]
print("Calculated 'Volume Allocation'.")

# 4. Count the total number of rows in the original data where "Classification" is "AF647-"
af647_count = len(df_original[df_original[CLASSIFICATION_COL] == 'AF647-'])
print(f"Found {af647_count} rows with '{CLASSIFICATION_COL}' as 'AF647-'.")

# 5. Prepare the new table for the Excel file
# Select relevant columns for the output from the calculated data
output_columns = [IMAGE_COL, OBJECT_ID_COL, CLASSIFICATION_COL, 'Volume Allocation']

# Ensure all required output columns exist in df_ch1_detections before selecting
# If some are missing (e.g., due to an empty df_ch1_detections), create an empty DataFrame with these columns
if df_ch1_detections.empty:
    df_output_calculated = pd.DataFrame(columns=output_columns)
else:
    # Check if all output_columns are present in df_ch1_detections
    # This is important if df_ch1_detections might be empty or not have all columns
    # For this specific logic, IMAGE_COL, OBJECT_ID_COL, CLASSIFICATION_COL should exist if df_ch1_detections is not empty
    # 'Volume Allocation' is newly created.
    df_output_calculated = df_ch1_detections[output_columns]


# Create a DataFrame for the zero-padded rows
if af647_count > 0:
    df_zeros = pd.DataFrame({
        IMAGE_COL: [''] * af647_count, # Or some placeholder
        OBJECT_ID_COL: [''] * af647_count, # Or some placeholder
        CLASSIFICATION_COL: ['AF647- (Padding)'] * af647_count, # To indicate origin
        'Volume Allocation': [0] * af647_count
    })
    # Concatenate the calculated data with the zero-padded data
    df_final_output = pd.concat([df_output_calculated, df_zeros], ignore_index=True)
else:
    df_final_output = df_output_calculated.copy() # Use copy if no zeros are added

print(f"Final output table has {len(df_final_output)} rows.")

# 6. Write the new table to a new Excel file
try:
    # Ensure the output directory exists (optional, but good practice if it might not)
    import os
    output_dir = os.path.dirname(OUTPUT_EXCEL_FILE)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"Created output directory: {output_dir}")

    df_final_output.to_excel(OUTPUT_EXCEL_FILE, index=False)
    print(f"Successfully created '{OUTPUT_EXCEL_FILE}' with the volume allocation data.")
except Exception as e:
    print(f"Error writing to Excel file '{OUTPUT_EXCEL_FILE}': {e}")