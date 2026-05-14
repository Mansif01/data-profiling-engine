from flask import Flask, render_template, request, jsonify
import pandas as pd
import numpy as np
import os

app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER): os.makedirs(UPLOAD_FOLDER)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER



def detect_custom_types(df):
    col_types = {}
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            if pd.api.types.is_bool_dtype(df[col]) or df[col].nunique() <= 2:
                col_types[col] = 'Boolean'
            else:
                col_types[col] = 'Numeric'
        elif pd.api.types.is_datetime64_any_dtype(df[col]):
            col_types[col] = 'Datetime'
        else:
            if df[col].nunique() < 50 or df[col].dtype == 'category':
                col_types[col] = 'Categorical'
            else:
                col_types[col] = 'Text'
    return col_types


# --- 2. PROFILING (Stats + Histograms + Outliers) ---
def calculate_profile(df, col_types):
    profile = {}
    for col, dtype in col_types.items():
        series = df[col].dropna()

        stats = {
            'dtype': dtype,
            'count': int(len(df)),
            'missing': int(df[col].isnull().sum()),
            'unique': int(df[col].nunique()),
            'distribution': {},
            'box_plot': {}
        }

        stats['missing_pct'] = round((stats['missing'] / len(df)) * 100, 1) if len(df) > 0 else 0

        if dtype == 'Numeric':
            stats['mean'] = round(float(series.mean()), 2)
            stats['min'] = round(float(series.min()), 2)
            stats['max'] = round(float(series.max()), 2)

            if len(series) > 0:
                try:
                    counts, bin_edges = np.histogram(series, bins=10)
                    stats['distribution'] = {
                        'type': 'histogram',
                        'labels': [f"{int(x)}" for x in bin_edges[:-1]],
                        'counts': counts.tolist()
                    }
                except:
                    pass

                try:
                    q1 = np.percentile(series, 25)
                    median = np.percentile(series, 50)

                    q3 = np.percentile(series, 75)
                    iqr = q3 - q1
                    lower_bound = q1 - (1.5 * iqr)
                    upper_bound = q3 + (1.5 * iqr)

                    outliers = series[(series < lower_bound) | (series > upper_bound)].tolist()

                    stats['box_plot'] = {
                        'min': float(series.min()),
                        'q1': float(q1),
                        'median': float(median),
                        'q3': float(q3),
                        'max': float(series.max()),
                        'lower_bound': float(lower_bound),
                        'upper_bound': float(upper_bound),
                        'outliers': outliers[:50]
                    }
                except Exception as e:
                    print(f"Boxplot error for {col}: {e}")

        elif dtype in ['Categorical', 'Boolean', 'Text']:
            top_vals = series.value_counts().head(10)
            stats['top'] = str(top_vals.index[0]) if not top_vals.empty else "N/A"
            stats['freq'] = int(top_vals.iloc[0]) if not top_vals.empty else 0
            stats['distribution'] = {
                'type': 'bar',
                'labels': top_vals.index.astype(str).tolist(),
                'counts': top_vals.values.tolist()
            }

        profile[col] = stats
    return profile



def calculate_correlations(df):
    numeric_df = df.select_dtypes(include=[np.number])
    if numeric_df.empty or numeric_df.shape[1] < 2: return []

    corr_matrix = numeric_df.corr().round(2)
    corr_data = []
    for i, row in enumerate(corr_matrix.index):
        for j, col in enumerate(corr_matrix.columns):
            val = corr_matrix.loc[row, col]
            if not np.isnan(val):
                corr_data.append({"x": col, "y": row, "value": val})
    return corr_data



def clean_json(obj):
    if isinstance(obj, float):
        if np.isnan(obj) or np.isinf(obj): return None
        return obj
    if isinstance(obj, dict): return {k: clean_json(v) for k, v in obj.items()}
    if isinstance(obj, list): return [clean_json(i) for i in obj]
    if isinstance(obj, (np.int64, np.int32)): return int(obj)
    return obj


# --- ROUTES ---
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/relationships')
def relationships():
    return render_template('relationships.html')


@app.route('/quality')
def quality():
    return render_template('quality.html')


@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files: return jsonify({'error': 'No file'}), 400
    file = request.files['file']
    if file.filename == '': return jsonify({'error': 'No selected file'}), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(filepath)

    try:
        df = pd.read_csv(filepath, keep_default_na=False, na_values=[''])
        if 'Capital' in df.columns and 'Name' in df.columns:
            df['Capital'] = df['Capital'].replace('', np.nan).fillna(df['Name'])
        for col in df.select_dtypes(include=['object']).columns:
            df[col] = df[col].astype(str).str.title()

        types = detect_custom_types(df)
        profile = calculate_profile(df, types)
        correlations = calculate_correlations(df)
        raw_data = df.to_dict(orient='records')

        return jsonify({
            'filename': file.filename,
            'rows': df.shape[0],
            'cols': df.shape[1],
            'profile': clean_json(profile),
            'correlations': clean_json(correlations),
            'raw_data': clean_json(raw_data)
        })

    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'error': str(e)}), 500



@app.route('/clean', methods=['POST'])
def clean_data():
    data = request.json
    filename = data.get('filename')
    col = data.get('column')
    action = data.get('action')

    if not filename or not col or not action:
        return jsonify({'error': 'Missing parameters'}), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404

    try:
        df = pd.read_csv(filepath, keep_default_na=False, na_values=[''])

        if action == 'drop_na':
            df = df.dropna(subset=[col])
        elif action == 'fill_mean' and pd.api.types.is_numeric_dtype(df[col]):
            df[col] = df[col].fillna(df[col].mean())
        elif action == 'fill_median' and pd.api.types.is_numeric_dtype(df[col]):
            df[col] = df[col].fillna(df[col].median())
        elif action == 'fill_zero' and pd.api.types.is_numeric_dtype(df[col]):
            df[col] = df[col].fillna(0)

        # Outlier handling
        elif action in ['drop_outliers', 'cap_outliers'] and pd.api.types.is_numeric_dtype(df[col]):
            q1 = df[col].quantile(0.25)
            q3 = df[col].quantile(0.75)
            iqr = q3 - q1
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr

            if action == 'drop_outliers':
                df = df[((df[col] >= lower) & (df[col] <= upper)) | df[col].isna()]
            elif action == 'cap_outliers':
                df[col] = df[col].clip(lower=lower, upper=upper)

        # Text handling
        elif action == 'fill_unknown':
            df[col] = df[col].fillna('Unknown')
        elif action == 'fill_mode':
            mode_val = df[col].mode()[0] if not df[col].mode().empty else 'Unknown'
            df[col] = df[col].fillna(mode_val)
        elif action == 'to_title':
            df[col] = df[col].astype(str).str.title()
        elif action == 'to_upper':
            df[col] = df[col].astype(str).str.upper()
        elif action == 'strip_spaces':
            df[col] = df[col].astype(str).str.strip()

        df.to_csv(filepath, index=False)

        types = detect_custom_types(df)
        profile = calculate_profile(df, types)
        correlations = calculate_correlations(df)
        raw_data = df.to_dict(orient='records')

        return jsonify({
            'filename': filename,
            'rows': df.shape[0],
            'cols': df.shape[1],
            'profile': clean_json(profile),
            'correlations': clean_json(correlations),
            'raw_data': clean_json(raw_data)
        })

    except Exception as e:
        print(f"Cleaning Error: {e}")
        return jsonify({'error': str(e)}), 500


# --- THE PREVIEW ROUTE (Does NOT modify file, returns Before/After) ---
@app.route('/preview', methods=['POST'])
def preview_data():
    data = request.json
    filename = data.get('filename')
    col = data.get('column')
    action = data.get('action')

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath): return jsonify({'error': 'File not found'}), 404

    try:
        df = pd.read_csv(filepath, keep_default_na=False, na_values=[''])
        df_preview = df.copy()

        # BEFORE stats
        types = detect_custom_types(df[[col]])
        before_stats = calculate_profile(df[[col]], types)[col]

        # Apply to GHOST copy
        if action == 'drop_na':
            df_preview = df_preview.dropna(subset=[col])
        elif action == 'fill_mean' and pd.api.types.is_numeric_dtype(df_preview[col]):
            df_preview[col] = df_preview[col].fillna(df_preview[col].mean())
        elif action == 'fill_median' and pd.api.types.is_numeric_dtype(df_preview[col]):
            df_preview[col] = df_preview[col].fillna(df_preview[col].median())
        elif action == 'fill_zero' and pd.api.types.is_numeric_dtype(df_preview[col]):
            df_preview[col] = df_preview[col].fillna(0)

        # Outlier handling
        elif action in ['drop_outliers', 'cap_outliers'] and pd.api.types.is_numeric_dtype(df_preview[col]):
            q1 = df_preview[col].quantile(0.25)
            q3 = df_preview[col].quantile(0.75)
            iqr = q3 - q1
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr

            if action == 'drop_outliers':
                df_preview = df_preview[
                    ((df_preview[col] >= lower) & (df_preview[col] <= upper)) | df_preview[col].isna()]
            elif action == 'cap_outliers':
                df_preview[col] = df_preview[col].clip(lower=lower, upper=upper)

        # Text handling
        elif action == 'fill_unknown':
            df_preview[col] = df_preview[col].fillna('Unknown')
        elif action == 'fill_mode':
            mode_val = df_preview[col].mode()[0] if not df_preview[col].mode().empty else 'Unknown'
            df_preview[col] = df_preview[col].fillna(mode_val)
        elif action == 'to_title':
            df_preview[col] = df_preview[col].astype(str).str.title()
        elif action == 'to_upper':
            df_preview[col] = df_preview[col].astype(str).str.upper()
        elif action == 'strip_spaces':
            df_preview[col] = df_preview[col].astype(str).str.strip()

        # AFTER stats
        types_after = detect_custom_types(df_preview[[col]])
        after_stats = calculate_profile(df_preview[[col]], types_after)[col]

        return jsonify({
            'before': clean_json(before_stats),
            'after': clean_json(after_stats)
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/preview_relationships', methods=['POST'])
def preview_relationships():
    data = request.json
    filename = data.get('filename')
    col = data.get('column')
    action = data.get('action')

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath): return jsonify({'error': 'File not found'}), 404

    try:
        df = pd.read_csv(filepath, keep_default_na=False, na_values=[''])
        df_preview = df.copy()

        # Apply the action to the GHOST copy (df_preview)
        if action == 'drop_na':
            df_preview = df_preview.dropna(subset=[col])
        elif action == 'fill_mean' and pd.api.types.is_numeric_dtype(df_preview[col]):
            df_preview[col] = df_preview[col].fillna(df_preview[col].mean())
        elif action == 'fill_median' and pd.api.types.is_numeric_dtype(df_preview[col]):
            df_preview[col] = df_preview[col].fillna(df_preview[col].median())
        elif action == 'fill_zero' and pd.api.types.is_numeric_dtype(df_preview[col]):
            df_preview[col] = df_preview[col].fillna(0)
        elif action in ['drop_outliers', 'cap_outliers'] and pd.api.types.is_numeric_dtype(df_preview[col]):
            q1 = df_preview[col].quantile(0.25)
            q3 = df_preview[col].quantile(0.75)
            iqr = q3 - q1
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr
            if action == 'drop_outliers':
                df_preview = df_preview[((df_preview[col] >= lower) & (df_preview[col] <= upper)) | df_preview[col].isna()]
            elif action == 'cap_outliers':
                df_preview[col] = df_preview[col].clip(lower=lower, upper=upper)

        # Calculate Correlations
        corr_before = calculate_correlations(df)
        corr_after = calculate_correlations(df_preview)

        # Grab raw numeric data for scatter plots (handling NaNs for JSON)
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        raw_before = df[numeric_cols].replace({np.nan: None}).to_dict(orient='records')
        raw_after = df_preview[numeric_cols].replace({np.nan: None}).to_dict(orient='records')

        return jsonify({
            'corr_before': clean_json(corr_before),
            'corr_after': clean_json(corr_after),
            'raw_before': clean_json(raw_before),
            'raw_after': clean_json(raw_after),
            'numeric_cols': numeric_cols
        })

    except Exception as e:
        print(f"Error in preview_relationships: {e}")
        return jsonify({'error': str(e)}), 500


from flask import send_file
import os


@app.route('/download_cleaned_data', methods=['GET'])
def download_cleaned_data():
    # Get the filename from the URL
    filename = request.args.get('filename')

    if not filename:
        return "No filename provided", 400

    # Find where the file is currently saved on your server
    # (Make sure this matches wherever your app saves the 'Applied' data!)
    filepath = os.path.join('uploads', filename)

    # Send the file to the user's browser as a download
    try:
        return send_file(
            filepath,
            as_attachment=True,
            download_name=f"Cleaned_{filename}",  # Adds "Cleaned_" to the front of the name!
            mimetype='text/csv'
        )
    except Exception as e:
        return str(e), 500


if __name__ == '__main__':
    app.run(debug=True, port=5000)