import pandas as pd
import numpy as np # For float('nan')

# --- !!! IMPORTANT: USER ACTION REQUIRED !!! ---
# (Placeholders largely same, but their usage for product/integrated intensity changes)
# === General Object Identification ===
NEW_OBJECT_TYPE_COLUMN = "Object type"
NEW_CELL_OBJECT_VALUE = "Cell"
DETECTION_OBJECT_VALUE = "Detection" # Used to initially filter for detection objects

# === Classified Detection Analysis (Properties & Integrated Intensity) ===
# These define the specific "Detection" objects we're interested in for detailed analysis
SPOT_PROPERTY_CLASSIFICATION_COL = "Classification"
SPOT_PROPERTY_INSIDE_NUCLEUS_VAL = "Inside Nucleus"
SPOT_PROPERTY_OUTSIDE_NUCLEUS_VAL = "Outside Nucleus"
# Column for Mean Intensity of these classified detections
SPOT_PROPERTY_MEAN_INTENSITY_COL = "Subcellular cluster: Channel 2: Mean channel intensity"
# !!! USER ACTION REQUIRED: Column for Area of these classified detections (for Integrated Intensity)
SPOT_PROPERTY_AREA_COL = "Subcellular cluster: Channel 2: Area" # <<< VERIFY THIS COLUMN NAME

# === Cell Analysis Placeholders ===
CELL_ROW_ORIGINAL_TOTAL_SPOT_COL = "Subcellular: Channel 2: Num single spots"
DETECTION_LOC_CLASSIFICATION_COL = "Classification" # For deriving per-cell counts
DETECTION_LOC_INSIDE_NUCLEUS_VAL = "Inside Nucleus" # For deriving per-cell counts
DETECTION_LOC_OUTSIDE_NUCLEUS_VAL = "Outside Nucleus" # For deriving per-cell counts
DETECTION_SUB_SPOT_COUNT_COL = "Num spots"

# === AF647 Cell Classification (on Cell rows) ===
AF647_STATUS_COLUMN = "Classification"
AF647_POSITIVE_VALUE = "AF647+"
AF647_NEGATIVE_VALUE = "AF647-"
# --- End of User Action Section ---

# Helper functions (categorize_cells_by_spot_count_series, map_count_to_category_label) remain the same

def categorize_cells_by_spot_count_series(spot_counts_series, column_prefix=""):
    categories = {
        f"{column_prefix}0_spots": 0, f"{column_prefix}1_spot": 0, f"{column_prefix}2_spots": 0,
        f"{column_prefix}3_spots": 0, f"{column_prefix}more_than_3_spots": 0
    }
    valid_spot_counts = pd.to_numeric(spot_counts_series, errors='coerce').fillna(0).astype(int)
    if not valid_spot_counts.empty:
        categories[f"{column_prefix}0_spots"] = (valid_spot_counts == 0).sum()
        categories[f"{column_prefix}1_spot"] = (valid_spot_counts == 1).sum()
        categories[f"{column_prefix}2_spots"] = (valid_spot_counts == 2).sum()
        categories[f"{column_prefix}3_spots"] = (valid_spot_counts == 3).sum()
        categories[f"{column_prefix}more_than_3_spots"] = (valid_spot_counts > 3).sum()
    else:
        print(f"  Note: No valid numeric spot counts in series for {column_prefix}categorization.")
    return categories

def map_count_to_category_label(count_val):
    numeric_count = pd.to_numeric(count_val, errors='coerce')
    final_count = 0 if pd.isna(numeric_count) else int(numeric_count)
    if final_count == 0: return "0 spots"
    elif final_count == 1: return "1 spot"
    elif final_count == 2: return "2 spots"
    elif final_count == 3: return "3 spots"
    elif final_count > 3: return ">3 spots"
    return "Unknown"

def analyze_excel(file_path, output_file):
    try:
        df = pd.read_excel(file_path, engine='openpyxl')

        # --- 1. Analysis of Detections Classified as Inside/Outside Nucleus ---
        # This section now handles both Mean Intensity AND Integrated Intensity for these groups
        print(f"\n--- Analyzing Detections classified as '{SPOT_PROPERTY_INSIDE_NUCLEUS_VAL}' or '{SPOT_PROPERTY_OUTSIDE_NUCLEUS_VAL}' (based on '{SPOT_PROPERTY_CLASSIFICATION_COL}') ---")
        
        # First, get all rows that are "Detection" objects
        all_detections_df = df[df[NEW_OBJECT_TYPE_COLUMN] == DETECTION_OBJECT_VALUE].copy() # Use .copy()

        # Then, filter these detections by their specific classification
        inside_classified_detections_df = all_detections_df[all_detections_df[SPOT_PROPERTY_CLASSIFICATION_COL] == SPOT_PROPERTY_INSIDE_NUCLEUS_VAL]
        outside_classified_detections_df = all_detections_df[all_detections_df[SPOT_PROPERTY_CLASSIFICATION_COL] == SPOT_PROPERTY_OUTSIDE_NUCLEUS_VAL]

        # Check for required columns on the base 'all_detections_df' or 'df' to ensure they exist before trying to access them
        if SPOT_PROPERTY_MEAN_INTENSITY_COL not in df.columns:
            raise KeyError(f"Required Mean Intensity column '{SPOT_PROPERTY_MEAN_INTENSITY_COL}' not found.")
        if SPOT_PROPERTY_AREA_COL not in df.columns: # New check for Area column
            raise KeyError(f"Required Area column '{SPOT_PROPERTY_AREA_COL}' for Integrated Intensity not found.")

        # --- For Detections INSIDE Nucleus ---
        inside_count = len(inside_classified_detections_df)
        # Mean Intensity Stats
        inside_mean_intensity_series = pd.to_numeric(inside_classified_detections_df[SPOT_PROPERTY_MEAN_INTENSITY_COL], errors='coerce')
        inside_mean_intensity_stat = inside_mean_intensity_series.mean() if inside_mean_intensity_series.notna().any() else np.nan
        inside_min_intensity_stat = inside_mean_intensity_series.min() if inside_mean_intensity_series.notna().any() else np.nan
        inside_max_intensity_stat = inside_mean_intensity_series.max() if inside_mean_intensity_series.notna().any() else np.nan
        # Integrated Intensity (Area * Mean Intensity) Stats
        inside_area_series = pd.to_numeric(inside_classified_detections_df[SPOT_PROPERTY_AREA_COL], errors='coerce')
        inside_integrated_intensity_series = inside_mean_intensity_series * inside_area_series
        inside_mean_integrated_intensity_stat = inside_integrated_intensity_series.mean() if inside_integrated_intensity_series.notna().any() else np.nan
        inside_min_integrated_intensity_stat = inside_integrated_intensity_series.min() if inside_integrated_intensity_series.notna().any() else np.nan
        inside_max_integrated_intensity_stat = inside_integrated_intensity_series.max() if inside_integrated_intensity_series.notna().any() else np.nan
        
        # --- For Detections OUTSIDE Nucleus ---
        outside_count = len(outside_classified_detections_df)
        # Mean Intensity Stats
        outside_mean_intensity_series = pd.to_numeric(outside_classified_detections_df[SPOT_PROPERTY_MEAN_INTENSITY_COL], errors='coerce')
        outside_mean_intensity_stat = outside_mean_intensity_series.mean() if outside_mean_intensity_series.notna().any() else np.nan
        outside_min_intensity_stat = outside_mean_intensity_series.min() if outside_mean_intensity_series.notna().any() else np.nan
        outside_max_intensity_stat = outside_mean_intensity_series.max() if outside_mean_intensity_series.notna().any() else np.nan
        # Integrated Intensity (Area * Mean Intensity) Stats
        outside_area_series = pd.to_numeric(outside_classified_detections_df[SPOT_PROPERTY_AREA_COL], errors='coerce')
        outside_integrated_intensity_series = outside_mean_intensity_series * outside_area_series
        outside_mean_integrated_intensity_stat = outside_integrated_intensity_series.mean() if outside_integrated_intensity_series.notna().any() else np.nan
        outside_min_integrated_intensity_stat = outside_integrated_intensity_series.min() if outside_integrated_intensity_series.notna().any() else np.nan
        outside_max_integrated_intensity_stat = outside_integrated_intensity_series.max() if outside_integrated_intensity_series.notna().any() else np.nan

        print(f"Number of Detections classified as '{SPOT_PROPERTY_INSIDE_NUCLEUS_VAL}': {inside_count}")
        print(f"  Mean Intensity: {inside_mean_intensity_stat:.2f} (Min: {inside_min_intensity_stat:.2f}, Max: {inside_max_intensity_stat:.2f})")
        print(f"  Integrated Intensity (Mean): {inside_mean_integrated_intensity_stat:.2f} (Min: {inside_min_integrated_intensity_stat:.2f}, Max: {inside_max_integrated_intensity_stat:.2f})")
        
        print(f"Number of Detections classified as '{SPOT_PROPERTY_OUTSIDE_NUCLEUS_VAL}': {outside_count}")
        print(f"  Mean Intensity: {outside_mean_intensity_stat:.2f} (Min: {outside_min_intensity_stat:.2f}, Max: {outside_max_intensity_stat:.2f})")
        print(f"  Integrated Intensity (Mean): {outside_mean_integrated_intensity_stat:.2f} (Min: {outside_min_integrated_intensity_stat:.2f}, Max: {outside_max_integrated_intensity_stat:.2f})")

        # --- 2. Cell-based Analysis (Deriving spot counts, AF647 Status) ---
        # (This section remains unchanged)
        print(f"\n--- Analyzing 'Cell' Objects and Deriving Per-Cell Spot Counts ---")
        cell_data_list = []
        current_cell_info = None
        cell_id_counter = 0 
        for idx, row in df.iterrows():
            if row[NEW_OBJECT_TYPE_COLUMN] == NEW_CELL_OBJECT_VALUE:
                if current_cell_info is not None: 
                    current_cell_info['derived_total_spots'] = current_cell_info['derived_spots_inside_nuc'] + \
                                                               current_cell_info['derived_spots_outside_nuc']
                    cell_data_list.append(current_cell_info)
                cell_id_counter += 1
                original_total_spots_val = pd.to_numeric(row.get(CELL_ROW_ORIGINAL_TOTAL_SPOT_COL), errors='coerce')
                current_cell_info = {
                    'cell_unique_id': cell_id_counter, 'original_index': idx,
                    'original_total_spots_on_cell_row': 0 if pd.isna(original_total_spots_val) else original_total_spots_val,
                    'af647_status': str(row.get(AF647_STATUS_COLUMN, 'Unknown')),
                    'derived_spots_inside_nuc': 0, 'derived_spots_outside_nuc': 0, 'derived_total_spots': 0 
                }
            elif row[NEW_OBJECT_TYPE_COLUMN] == DETECTION_OBJECT_VALUE and current_cell_info is not None:
                detection_classification = str(row.get(DETECTION_LOC_CLASSIFICATION_COL, 'Unclassified'))
                spots_val = pd.to_numeric(row.get(DETECTION_SUB_SPOT_COUNT_COL), errors='coerce')
                spots_for_this_detection = 0 if pd.isna(spots_val) else spots_val
                if detection_classification == DETECTION_LOC_INSIDE_NUCLEUS_VAL:
                    current_cell_info['derived_spots_inside_nuc'] += spots_for_this_detection
                elif detection_classification == DETECTION_LOC_OUTSIDE_NUCLEUS_VAL:
                    current_cell_info['derived_spots_outside_nuc'] += spots_for_this_detection
        if current_cell_info is not None: 
            current_cell_info['derived_total_spots'] = current_cell_info['derived_spots_inside_nuc'] + \
                                                       current_cell_info['derived_spots_outside_nuc']
            cell_data_list.append(current_cell_info)
        derived_cell_df = pd.DataFrame(cell_data_list)
        total_cells = len(derived_cell_df)
        print(f"Total Number of Cells Processed for Derived Counts: {total_cells}")
        num_total_af647_positive, num_total_af647_negative = 0,0
        num_af647_positive_with_derived_total_spots, num_af647_negative_with_derived_total_spots = 0,0
        num_unclassified_af647_status = 0
        derived_total_spot_categories, inside_nuc_spot_categories, outside_nuc_spot_categories = {}, {}, {}
        combination_counts_df = pd.DataFrame()
        if total_cells > 0:
            print(f"\n  Categorizing cells by DERIVED TOTAL spots (Sum of derived inside + outside):")
            derived_total_spot_categories = categorize_cells_by_spot_count_series(derived_cell_df['derived_total_spots'], "derived_total_")
            for cat_name, count_val in derived_total_spot_categories.items(): print(f"    Cells with {cat_name.replace('derived_total_', '')}: {count_val}")
            print(f"\n  Categorizing cells by DERIVED INSIDE NUCLEUS spots:")
            inside_nuc_spot_categories = categorize_cells_by_spot_count_series(derived_cell_df['derived_spots_inside_nuc'], "derived_inside_nuc_")
            for cat_name, count_val in inside_nuc_spot_categories.items(): print(f"    Cells with {cat_name.replace('derived_inside_nuc_', '')} (inside nucleus): {count_val}")
            print(f"\n  Categorizing cells by DERIVED OUTSIDE NUCLEUS spots:")
            outside_nuc_spot_categories = categorize_cells_by_spot_count_series(derived_cell_df['derived_spots_outside_nuc'], "derived_outside_nuc_")
            for cat_name, count_val in outside_nuc_spot_categories.items(): print(f"    Cells with {cat_name.replace('derived_outside_nuc_', '')} (outside nucleus): {count_val}")
            if 'derived_spots_inside_nuc' in derived_cell_df.columns: derived_cell_df['inside_nuc_cat_label'] = derived_cell_df['derived_spots_inside_nuc'].apply(map_count_to_category_label)
            else: derived_cell_df['inside_nuc_cat_label'] = "N/A"
            if 'derived_spots_outside_nuc' in derived_cell_df.columns: derived_cell_df['outside_nuc_cat_label'] = derived_cell_df['derived_spots_outside_nuc'].apply(map_count_to_category_label)
            else: derived_cell_df['outside_nuc_cat_label'] = "N/A"
            if 'inside_nuc_cat_label' in derived_cell_df.columns and 'outside_nuc_cat_label' in derived_cell_df.columns and \
               not (derived_cell_df['inside_nuc_cat_label'] == "N/A").all() and not (derived_cell_df['outside_nuc_cat_label'] == "N/A").all():
                combination_counts_df = derived_cell_df.groupby(['inside_nuc_cat_label', 'outside_nuc_cat_label']).size().unstack(fill_value=0)
                category_labels = ["0 spots", "1 spot", "2 spots", "3 spots", ">3 spots", "Unknown"]
                present_inside_labels = sorted([lbl for lbl in derived_cell_df['inside_nuc_cat_label'].unique() if lbl in category_labels], key=category_labels.index)
                present_outside_labels = sorted([lbl for lbl in derived_cell_df['outside_nuc_cat_label'].unique() if lbl in category_labels], key=category_labels.index)
                combination_counts_df = combination_counts_df.reindex(index=present_inside_labels, columns=present_outside_labels, fill_value=0)
                combination_counts_df.index.name = "Inside Nucleus Spot Category"
                combination_counts_df.columns.name = "Outside Nucleus Spot Category"
                print("\n  Cell Counts by Combination of Inside/Outside Nucleus Spot Categories:")
                with pd.option_context('display.max_rows', None, 'display.max_columns', None, 'display.width', 1000): print(combination_counts_df)
            else: print("Warning: Could not create combination matrix.")
            print(f"\n  AF647 Classification (from Cell row column '{AF647_STATUS_COLUMN}'):")
            is_af647_positive_mask = (derived_cell_df['af647_status'] == str(AF647_POSITIVE_VALUE))
            is_af647_negative_mask = (derived_cell_df['af647_status'] == str(AF647_NEGATIVE_VALUE))
            num_total_af647_positive = is_af647_positive_mask.sum()
            num_total_af647_negative = is_af647_negative_mask.sum()
            num_unclassified_af647_status = total_cells - (num_total_af647_positive + num_total_af647_negative)
            print(f"    Total '{AF647_POSITIVE_VALUE}': {num_total_af647_positive}")
            print(f"    Total '{AF647_NEGATIVE_VALUE}': {num_total_af647_negative}")
            if num_unclassified_af647_status > 0: print(f"    Total Unclassified/Other AF647: {num_unclassified_af647_status}")
            cell_has_any_derived_total_spots_mask = (derived_cell_df['derived_total_spots'].astype(float) > 0)
            num_af647_positive_with_derived_total_spots = (is_af647_positive_mask & cell_has_any_derived_total_spots_mask).sum()
            num_af647_negative_with_derived_total_spots = (is_af647_negative_mask & cell_has_any_derived_total_spots_mask).sum()
            print(f"    '{AF647_POSITIVE_VALUE}' cells with any DERIVED total spots: {num_af647_positive_with_derived_total_spots}")
            print(f"    '{AF647_NEGATIVE_VALUE}' cells with any DERIVED total spots: {num_af647_negative_with_derived_total_spots}")
        else:
            print("No cell data derived. Cell-based statistics will be zero or based on empty data.")
        print("-" * 30)

        # --- Output DataFrames ---
        # UPDATED: df_classified_detections_summary now includes Integrated Intensity
        df_classified_detections_summary = pd.DataFrame({
            "Detection Category": [f"Detections: {SPOT_PROPERTY_INSIDE_NUCLEUS_VAL}", f"Detections: {SPOT_PROPERTY_OUTSIDE_NUCLEUS_VAL}"],
            "Count": [inside_count, outside_count],
            f"Mean Intensity ({SPOT_PROPERTY_MEAN_INTENSITY_COL})": [inside_mean_intensity_stat, outside_mean_intensity_stat],
            f"Min Mean Intensity": [inside_min_intensity_stat, outside_min_intensity_stat],
            f"Max Mean Intensity": [inside_max_intensity_stat, outside_max_intensity_stat],
            f"Mean Integrated Intensity (Area*MeanInt)": [inside_mean_integrated_intensity_stat, outside_mean_integrated_intensity_stat],
            f"Min Integrated Intensity": [inside_min_integrated_intensity_stat, outside_min_integrated_intensity_stat],
            f"Max Integrated Intensity": [inside_max_integrated_intensity_stat, outside_max_integrated_intensity_stat]
        })

        df_derived_total_spot_cats = pd.DataFrame({
            "Category (Derived Total Spots)": [k.replace('derived_total_', '').replace('_spots', ' spots') for k in derived_total_spot_categories.keys()],
            "Cell Count": list(derived_total_spot_categories.values())
        }) if derived_total_spot_categories else pd.DataFrame()
        df_inside_nuc_spot_cats = pd.DataFrame({
            "Category (Derived Inside Nucleus Spots)": [k.replace('derived_inside_nuc_', '').replace('_spots', ' spots') for k in inside_nuc_spot_categories.keys()],
            "Cell Count": list(inside_nuc_spot_categories.values())
        }) if inside_nuc_spot_categories else pd.DataFrame()
        df_outside_nuc_spot_cats = pd.DataFrame({
            "Category (Derived Outside Nucleus Spots)": [k.replace('derived_outside_nuc_', '').replace('_spots', ' spots') for k in outside_nuc_spot_categories.keys()],
            "Cell Count": list(outside_nuc_spot_categories.values())
        }) if outside_nuc_spot_categories else pd.DataFrame()
        df_af647_cell_stats = pd.DataFrame([
            {"Metric": f"Total cells classified as '{AF647_POSITIVE_VALUE}'", "Count": num_total_af647_positive},
            {"Metric": f"Total cells classified as '{AF647_NEGATIVE_VALUE}'", "Count": num_total_af647_negative},
            {"Metric": f"'{AF647_POSITIVE_VALUE}' cells with any DERIVED total spots", "Count": num_af647_positive_with_derived_total_spots},
            {"Metric": f"'{AF647_NEGATIVE_VALUE}' cells with any DERIVED total spots", "Count": num_af647_negative_with_derived_total_spots}
        ] + ([{"Metric": "Total cells with other/unspecified AF647 status", "Count": num_unclassified_af647_status}] if num_unclassified_af647_status > 0 and total_cells > 0 else []))
        
        # REMOVED: df_detection_integrated_intensity_summary (for ALL detections) as it's now part of df_classified_detections_summary

        # Save to Excel
        with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
            df_classified_detections_summary.to_excel(writer, sheet_name="ClassifiedDetections_Summary", index=False) # UPDATED Sheet Name
            if not df_derived_total_spot_cats.empty: df_derived_total_spot_cats.to_excel(writer, sheet_name="Cell_DerivedTotalSpot_Cats", index=False)
            if not df_inside_nuc_spot_cats.empty: df_inside_nuc_spot_cats.to_excel(writer, sheet_name="Cell_DerivedInsideNuc_Cats", index=False)
            if not df_outside_nuc_spot_cats.empty: df_outside_nuc_spot_cats.to_excel(writer, sheet_name="Cell_DerivedOutsideNuc_Cats", index=False)
            if not combination_counts_df.empty: combination_counts_df.to_excel(writer, sheet_name="Cell_Spot_Location_Combinations")
            else: pd.DataFrame().to_excel(writer, sheet_name="Cell_Spot_Location_Combinations")
            if not df_af647_cell_stats.empty: df_af647_cell_stats.to_excel(writer, sheet_name="AF647_Cell_Stats", index=False)
            
            # Individual Mean Intensities for specific classified Detections
            mean_intensity_col_in_name = f"MeanIntensity_{SPOT_PROPERTY_INSIDE_NUCLEUS_VAL.replace(' ', '_')}"
            if inside_mean_intensity_series.notna().any(): inside_mean_intensity_series.dropna().to_frame(name=mean_intensity_col_in_name).to_excel(writer, sheet_name="InsideNuc_Detection_MeanIntensities", index=False) # Sheet name more specific
            else: pd.DataFrame(columns=[mean_intensity_col_in_name]).to_excel(writer, sheet_name="InsideNuc_Detection_MeanIntensities", index=False)
            
            mean_intensity_col_out_name = f"MeanIntensity_{SPOT_PROPERTY_OUTSIDE_NUCLEUS_VAL.replace(' ', '_')}"
            if outside_mean_intensity_series.notna().any(): outside_mean_intensity_series.dropna().to_frame(name=mean_intensity_col_out_name).to_excel(writer, sheet_name="OutsideNuc_Detection_MeanIntensities", index=False) # Sheet name more specific
            else: pd.DataFrame(columns=[mean_intensity_col_out_name]).to_excel(writer, sheet_name="OutsideNuc_Detection_MeanIntensities", index=False)

            # NEW: Individual Integrated Intensities for classified Detections
            integrated_intensity_col_in_name = f"IntegratedIntensity_{SPOT_PROPERTY_INSIDE_NUCLEUS_VAL.replace(' ', '_')}"
            if inside_integrated_intensity_series.notna().any():
                inside_integrated_intensity_series.dropna().to_frame(name=integrated_intensity_col_in_name).to_excel(writer, sheet_name="InsideNuc_Detection_IntegratedInt", index=False)
            else: pd.DataFrame(columns=[integrated_intensity_col_in_name]).to_excel(writer, sheet_name="InsideNuc_Detection_IntegratedInt", index=False)

            integrated_intensity_col_out_name = f"IntegratedIntensity_{SPOT_PROPERTY_OUTSIDE_NUCLEUS_VAL.replace(' ', '_')}"
            if outside_integrated_intensity_series.notna().any():
                outside_integrated_intensity_series.dropna().to_frame(name=integrated_intensity_col_out_name).to_excel(writer, sheet_name="OutsideNuc_Detection_IntegratedInt", index=False)
            else: pd.DataFrame(columns=[integrated_intensity_col_out_name]).to_excel(writer, sheet_name="OutsideNuc_Detection_IntegratedInt", index=False)
            
            # REMOVED: Sheets for "AllDetections_Product_Summary" and "AllDetections_Individual_Products"
            
            if not derived_cell_df.empty:
                cols_to_save = ['cell_unique_id', 'original_total_spots_on_cell_row', 
                                'derived_spots_inside_nuc', 'derived_spots_outside_nuc', 
                                'derived_total_spots', 'af647_status',
                                'inside_nuc_cat_label', 'outside_nuc_cat_label']
                cols_to_save_existing = [col for col in cols_to_save if col in derived_cell_df.columns]
                derived_cell_df[cols_to_save_existing].to_excel(writer, sheet_name="Derived_Cell_Spot_Counts", index=False)

        print(f"\nResults successfully saved to {output_file}")

    except FileNotFoundError:
        print(f"Error: Input file not found at {file_path}")
    except KeyError as e:
        print(f"Error: A required column was not found: {e}")
        print("Please double-check ALL placeholder column names at the top of the script.")
        try:
            df_cols = pd.read_excel(file_path, engine='openpyxl', nrows=0).columns.tolist()
            print(f"\nColumns found in '{file_path}':\n- " + "\n- ".join(df_cols))
        except Exception as read_err: print(f"Could not read columns from file to help debug: {read_err}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        import traceback
        traceback.print_exc()

# --- Run the function with your file paths ---
input_file = "M:/Gr_Wenger/Stana Burger/20250415_Experiment108_TCKellyMCF7/Quantification/8h/ExcelFiles/exp108_scene2_Nx_Epo_EXONINTRON.xlsx"
output_file = "M:/Gr_Wenger/Stana Burger/20250415_Experiment108_TCKellyMCF7/Quantification/8h/8h_Analysis_Results_exp108_NX_scene2_Epo_Exon_Intron.xlsx"

analyze_excel(input_file, output_file)

print("\n--- Script Execution Finished ---")
print(f"IMPORTANT: Integrated Intensity (Area*MeanIntensity) is now calculated SEPARATELY for")
print(f"  '{SPOT_PROPERTY_INSIDE_NUCLEUS_VAL}' and '{SPOT_PROPERTY_OUTSIDE_NUCLEUS_VAL}' detections.")
print(f"  The summary is in 'ClassifiedDetections_Summary'. Individual values are in new sheets.")
print(f"  The old 'AllDetections...' sheets for integrated intensity have been removed.")
print(f"Verify placeholder 'SPOT_PROPERTY_AREA_COL' = '{SPOT_PROPERTY_AREA_COL}' is correct for these detections.")