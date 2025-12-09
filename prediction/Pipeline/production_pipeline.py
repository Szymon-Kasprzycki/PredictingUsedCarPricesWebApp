
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score, mean_squared_error
import joblib
from datetime import datetime
import pandas as pd
import numpy as np
import os


class FeatureEngineeringTransformer(BaseEstimator, TransformerMixin):    
    def __init__(self, equipment_cols=None):
        self.equipment_cols = equipment_cols or []
        
    def fit(self, X, y=None):
        return self

    def transform(self, X, y=None):
        X_transformed = X.copy()
        
        current_year = datetime.now().year
        X_transformed['car_age'] = current_year - X_transformed['year']
        
        X_transformed['mileage_per_year'] = np.where(
            (X_transformed['car_age'] + 1) > 0,
            X_transformed['mileage'] / (X_transformed['car_age'] + 1),
            0
        )

        existing_equipment = [
            col for col in self.equipment_cols if col in X_transformed.columns
        ]
        if existing_equipment:
            X_transformed[existing_equipment] = X_transformed[
                existing_equipment
            ].fillna(0)
            X_transformed['equipment_count'] = X_transformed[
                existing_equipment
            ].sum(axis=1)
        else:
            X_transformed['equipment_count'] = 0

        X_transformed['power_to_capacity_ratio'] = np.where(
            X_transformed['engine_capacity'] > 0,
            X_transformed['engine_power'] / X_transformed['engine_capacity'],
            0
        )
        X_transformed.replace([np.inf, -np.inf], 0, inplace=True)
        X_transformed['power_to_capacity_ratio'] = X_transformed[
            'power_to_capacity_ratio'
        ].fillna(0)

        premium_brands = [
            'bmw', 'mercedes-benz', 'audi', 'porsche', 'lexus', 'volvo',
            'jaguar', 'land-rover', 'alfa-romeo'
        ]
        X_transformed['is_premium_brand'] = X_transformed['make'].isin(
            premium_brands
        ).astype(int)

        def categorize_capacity(capacity):
            if capacity <= 1200:
                return 'small'
            elif capacity <= 1600:
                return 'medium_small'
            elif capacity <= 2000:
                return 'medium_large'
            elif capacity <= 3000:
                return 'large'
            else:
                return 'very_large'
        
        X_transformed['engine_capacity_category'] = X_transformed[
            'engine_capacity'
        ].apply(categorize_capacity)

        def categorize_power(power):
            if power < 100:
                return 'economy'
            elif power <= 150:
                return 'standard'
            elif power <= 250:
                return 'performance'
            else:
                return 'high_performance'
        
        X_transformed['power_category'] = X_transformed[
            'engine_power'
        ].apply(categorize_power)

        X_transformed['car_age_squared'] = X_transformed['car_age'] ** 2
        
        return X_transformed


class TargetEncoder(BaseEstimator, TransformerMixin):
    def __init__(self, high_card_features):
        self.high_card_features = high_card_features
        self.maps = {}
        self.global_mean = 0

    def fit(self, X, y):
        self.global_mean = y.mean()
        X_temp = X.copy()
        X_temp['target'] = y
        for feature in self.high_card_features:
            if feature in X_temp.columns:
                self.maps[feature] = X_temp.groupby(feature)['target'].mean()
        return self

    def transform(self, X, y=None):
        X_transformed = X.copy()
        for feature in self.high_card_features:
            if feature in X_transformed.columns:
                mapped = X_transformed[feature].map(self.maps.get(feature, {}))
                X_transformed[feature + '_encoded'] = mapped.fillna(self.global_mean)
                X_transformed = X_transformed.drop(columns=[feature])
        return X_transformed

def create_sklearn_gb_pipeline(trained_model=None, equipment_cols=None):
    """
    Create a complete preprocessing and prediction pipeline for Sklearn GB.
    
    Parameters:
    -----------
    trained_model : GradientBoostingRegressor, optional
        Pre-trained model. If None, creates a new model with default params.
    equipment_cols : list, optional
        List of equipment column names
    
    Returns:
    --------
    tuple : (pipeline, feature_cols, numeric_cols)
    """
    
    if equipment_cols is None:
        equipment_cols = []
    
    numeric_features = [
        'year', 'mileage', 'engine_capacity', 'engine_power'
    ]
    
    optional_numeric = ['door_count', 'nr_seats']
    
    categorical_low_card = [
        'fuel_type', 'gearbox', 'body_type', 'color',
        'engine_capacity_category', 'power_category'
    ]
    
    categorical_high_card = ['make', 'model']
    
    all_feature_cols = (
        numeric_features + 
        optional_numeric +
        categorical_high_card + 
        ['fuel_type', 'gearbox', 'body_type', 'color'] + 
        equipment_cols
    )
    
    all_feature_cols = list(dict.fromkeys(all_feature_cols))
    
    numeric_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='median'))
    ])
    
    categorical_low_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='constant', fill_value='unknown')),
        ('onehot', OneHotEncoder(handle_unknown='ignore', drop='first'))
    ])
    
    preprocessor = ColumnTransformer(
        transformers=[
            ('num', numeric_transformer, 
             ['mileage', 'engine_capacity', 'engine_power', 'car_age',
              'mileage_per_year', 'equipment_count', 'power_to_capacity_ratio',
              'is_premium_brand', 'car_age_squared']),
            ('cat_low', categorical_low_transformer, categorical_low_card)
        ],
        remainder='drop'
    )
    
    if trained_model is None:
        trained_model = GradientBoostingRegressor(
            n_estimators=200,
            learning_rate=0.1,
            max_depth=6,
            subsample=0.8,
            random_state=42,
            verbose=0
        )
    
    full_pipeline = Pipeline(steps=[
        ('feature_engineering', FeatureEngineeringTransformer(equipment_cols)),
        ('target_encoding', TargetEncoder(categorical_high_card)),
        ('preprocessing', preprocessor),
        ('regressor', trained_model)
    ])
    
    return full_pipeline, all_feature_cols, numeric_features


def save_model_bundle(
    pipeline,
    feature_cols,
    numeric_cols,
    equipment_cols,
    model_metadata=None,
    output_file='sklearn_gb_model_bundle.joblib'
):
    """
    Save the complete model bundle.
    
    Parameters:
    -----------
    pipeline : Pipeline
        Fitted pipeline
    feature_cols : list
        List of required feature column names
    numeric_cols : list
        List of numeric column names
    equipment_cols : list
        List of equipment column names
    model_metadata : dict, optional
        Additional metadata about the model
    output_file : str
        Output filename
    
    Returns:
    --------
    dict : The saved bundle
    """
    
    if model_metadata is None:
        model_metadata = {}
    
    bundle = {
        "pipeline": pipeline,
        "feature_cols": feature_cols,
        "numeric_cols": numeric_cols,
        "equipment_cols": equipment_cols,
        "model_type": "sklearn_gradient_boosting",
        "metadata": {
            "description": "Car price prediction with Sklearn GradientBoosting",
            "author": "Jakub Machura",
            "timestamp": datetime.now().isoformat(),
            "model_params": pipeline.named_steps['regressor'].get_params(),
            **model_metadata
        }
    }
    
    joblib.dump(bundle, output_file)
    print(f"Model bundle saved to'{output_file}'")
    
    return bundle


def load_and_predict(bundle_path, raw_data):
    """
    Load bundle and make predictions on raw data.
    
    Parameters:
    -----------
    bundle_path : str
        Path to the saved bundle
    raw_data : pd.DataFrame
        Raw input data with required columns
    
    Returns:
    --------
    np.ndarray : Predicted prices (original scale)
    """
    
    bundle = joblib.load(bundle_path)
    print(f"  Bundle loaded from '{bundle_path}'")
    print(f"  Model type: {bundle['model_type']}")
    print(f"  Created: {bundle['metadata']['timestamp']}")
    
    missing_cols = set(bundle['feature_cols']) - set(raw_data.columns)
    if missing_cols:
        print(f"Warning: Missing columns: {missing_cols}")
        for col in missing_cols:
            if col in bundle.get('equipment_cols', []):
                raw_data[col] = 0
            elif col in ['door_count', 'nr_seats']:
                raw_data[col] = raw_data[col].median() if col in raw_data.columns else 0
            else:
                raw_data[col] = 'unknown'
    
    X = raw_data[bundle['feature_cols']].copy()
    
    predicted_log_price = bundle['pipeline'].predict(X)
    
    predicted_price = np.expm1(predicted_log_price)
    
    return predicted_price


class CarPricePredictor:
    """
    Convenient wrapper class for car price prediction.
    """
    
    def __init__(self, bundle_path):
        """
        Initialize predictor with saved bundle.
        
        Parameters:
        -----------
        bundle_path : str
            Path to the saved model bundle
        """
        self.bundle = joblib.load(bundle_path)
        self.pipeline = self.bundle['pipeline']
        self.feature_cols = self.bundle['feature_cols']
        self.equipment_cols = self.bundle.get('equipment_cols', [])
        print(f"  CarPricePredictor initialized")
        print(f"  Model: {self.bundle['model_type']}")
    
    def predict(self, car_data):
        """
        Predict price for car(s).
        
        Parameters:
        -----------
        car_data : dict or pd.DataFrame
            Car features
        
        Returns:
        --------
        float or np.ndarray : Predicted price(s)
        """
        if isinstance(car_data, dict):
            df = pd.DataFrame([car_data])
        else:
            df = car_data.copy()
        
        missing_cols = set(self.feature_cols) - set(df.columns)
        for col in missing_cols:
            if col in self.equipment_cols:
                df[col] = 0
            elif col in ['door_count', 'nr_seats']:
                df[col] = 4 if col == 'door_count' else 5
            else:
                df[col] = 'unknown'
        
        X = df[self.feature_cols]
        predicted_log_price = self.pipeline.predict(X)
        predicted_price = np.expm1(predicted_log_price)
        
        return predicted_price[0] if len(predicted_price) == 1 else predicted_price
    
    def get_model_info(self):
        """Get information about the loaded model."""
        return self.bundle['metadata']


def load_data_with_validation(file_path):
    """
    Load and validate the cleaned data file.
    
    Parameters:
    -----------
    file_path : str
        Path to the cleaned data CSV
    
    Returns:
    --------
    tuple : (df, equipment_cols)
    """
    print(f"\nLoading data from: {file_path}")
    
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Data file not found: {file_path}")
    
    df = pd.read_csv(file_path)
    print(f"    Loaded {len(df)} records")
    print(f"    Columns: {len(df.columns)}")
    
    all_equipment_cols = [
        'bluetooth_interface', 'radio', 'hands_free_system', 'usb_in',
        'sport_seats_front', 'leather_steering_wheel', 'rain_sensor',
        'power_windows_front', 'tinted_rear_windows', 'esp',
        'power_assisted_brakes', 'driver_airbag', 'passenger_airbag',
        'head_airbags_front', 'side_airbag_driver', 'child_seat_fixation'
    ]
    
    available_equipment = [col for col in all_equipment_cols if col in df.columns]
    missing_equipment = set(all_equipment_cols) - set(available_equipment)
    
    if missing_equipment:
        print(f"\n⚠ Equipment columns status:")
        print(f"  Found: {len(available_equipment)}/{len(all_equipment_cols)}")
        print(f"  Missing: {len(missing_equipment)}")
        
        for col in missing_equipment:
            df[col] = 0
        
        print(f" Added missing equipment columns with default value 0")
        equipment_cols = all_equipment_cols
    else:
        print(f" All {len(all_equipment_cols)} equipment columns found")
        equipment_cols = all_equipment_cols
    
    required_cols = ['make', 'model', 'year', 'mileage', 'engine_capacity', 
                     'engine_power', 'fuel_type', 'gearbox', 'body_type', 
                     'color', 'price']
    
    missing_required = set(required_cols) - set(df.columns)
    if missing_required:
        raise ValueError(f"Missing required columns: {missing_required}")
    
    print(f" All required columns present")
    
    return df, equipment_cols


if __name__ == "__main__":

    print("Creating Sklearn GradientBoosting Production Pipeline")
    CLEANED_DATA_PATH = "Prediction\EDA\cleaned_car_data.csv"
    TRAINED_MODEL_PATH = "Prediction\Model\model_sklearn_gb.joblib"
    OUTPUT_BUNDLE_PATH = 'sklearn_gb_model_bundle.joblib'
    
    try:
        df, equipment_cols = load_data_with_validation(CLEANED_DATA_PATH)
    except Exception as e:
        print(f"\nError loading data: {e}")
        print("\nPlease ensure:")
        print("  1. The EDA notebook has been run")
        print("  2. The cleaned_car_data.csv file exists")
        print("  3. The file contains all required columns")
        exit(1)
    

    
    try:
        if os.path.exists(TRAINED_MODEL_PATH):
            trained_model = joblib.load(TRAINED_MODEL_PATH)
            print(f"Loaded pre-trained model from: {TRAINED_MODEL_PATH}")
        else:
            print(f"No pre-trained model found at: {TRAINED_MODEL_PATH}")
            print("Will train a new model")
            trained_model = None
    except Exception as e:
        print(f"Error loading model: {e}")
        print("Will train a new model")
        trained_model = None
    
    
    pipeline, feature_cols, numeric_cols = create_sklearn_gb_pipeline(
        trained_model=trained_model,
        equipment_cols=equipment_cols
    )
    print(f"  Pipeline created")
    print(f"  Total input features: {len(feature_cols)}")
    print(f"  Numeric features: {len(numeric_cols)}")
    print(f"  Equipment features: {len(equipment_cols)}")
    

    missing_features = set(feature_cols) - set(df.columns)
    if missing_features:
        print(f"Missing features detected: {missing_features}")
        for col in missing_features:
            if col in equipment_cols:
                df[col] = 0
            elif col in ['door_count', 'nr_seats']:
                df[col] = 4 if col == 'door_count' else 5
            else:
                df[col] = 'unknown'
        print(f"Added missing features with default values")
    
    X_raw = df[feature_cols].copy()
    y = np.log1p(df['price'])
    
    print(f"Data prepared")
    print(f"  X shape: {X_raw.shape}")
    print(f"  y shape: {y.shape}")
    

    
    try:
        pipeline.fit(X_raw, y)
        print("Pipeline fitted successfully")
    except Exception as e:
        print(f"Error fitting pipeline: {e}")
        exit(1)
    

    y_pred_log = pipeline.predict(X_raw)
    y_pred = np.expm1(y_pred_log)
    y_actual = df['price'].values
    
    mae = mean_absolute_error(y_actual, y_pred)
    rmse = np.sqrt(mean_squared_error(y_actual, y_pred))
    r2 = r2_score(y_actual, y_pred)
    
    print(f"Training Set Performance:")
    print(f"  MAE:  {mae:>12,.2f} PLN")
    print(f"  RMSE: {rmse:>12,.2f} PLN")
    print(f"  R²:   {r2:>12.4f}")
    
    # Calculate accuracy within error margins
    errors_pct = np.abs(y_pred - y_actual) / y_actual * 100
    within_5 = (errors_pct <= 5).sum()
    within_10 = (errors_pct <= 10).sum()
    within_20 = (errors_pct <= 20).sum()
    total = len(errors_pct)
    
    print(f"\nPrediction Accuracy:")
    print(f"  Within  5% error: {within_5:>6,d} ({within_5/total*100:>5.2f}%)")
    print(f"  Within 10% error: {within_10:>6,d} ({within_10/total*100:>5.2f}%)")
    print(f"  Within 20% error: {within_20:>6,d} ({within_20/total*100:>5.2f}%)")
    
    model_metadata = {
        'training_samples': len(df),
        'training_mae': float(mae),
        'training_rmse': float(rmse),
        'training_r2': float(r2),
        'accuracy_5pct': float(within_5/total*100),
        'accuracy_10pct': float(within_10/total*100),
        'accuracy_20pct': float(within_20/total*100)
    }

    
    bundle = save_model_bundle(
        pipeline,
        feature_cols,
        numeric_cols,
        equipment_cols,
        model_metadata=model_metadata,
        output_file=OUTPUT_BUNDLE_PATH
    )

    
    # Test with sample data
    n_samples = min(5, len(df))
    sample_data = df.iloc[:n_samples][feature_cols]
    predicted_prices = load_and_predict(OUTPUT_BUNDLE_PATH, sample_data)
    actual_prices = df.iloc[:n_samples]['price'].values
    
    print("\nSample Predictions:")
    print("-" * 70)
    print(f"{'Car':<5} {'Predicted':>12} {'Actual':>12} {'Error':>12} {'Error %':>10}")
    print("-" * 70)
    
    for i in range(n_samples):
        error = abs(predicted_prices[i] - actual_prices[i])
        error_pct = (error / actual_prices[i]) * 100
        print(f"{i+1:<5} {predicted_prices[i]:>12,.0f} {actual_prices[i]:>12,.0f} "
              f"{error:>12,.0f} {error_pct:>9.2f}%")
    

    predictor = CarPricePredictor(OUTPUT_BUNDLE_PATH)
    
    test_car = df.iloc[0][feature_cols].to_dict()
    predicted_price = predictor.predict(test_car)
    actual_price = df.iloc[0]['price']
    
    print(f"\nSingle Car Prediction:")
    print(f"  Make/Model: {test_car.get('make', 'N/A')} {test_car.get('model', 'N/A')}")
    print(f"  Year:       {test_car.get('year', 'N/A')}")
    print(f"  Predicted:  {predicted_price:>12,.2f} PLN")
    print(f"  Actual:     {actual_price:>12,.2f} PLN")
    print(f"  Error:      {abs(predicted_price - actual_price):>12,.2f} PLN")
    print(f"  Error %:    {abs(predicted_price - actual_price)/actual_price*100:>11.2f}%")
    

    
    print("Files Created:")
    print(f"  • {OUTPUT_BUNDLE_PATH}")
    
    print("Model Information:")
    info = predictor.get_model_info()
    for key, value in info.items():
        if key != 'model_params':
            if isinstance(value, float):
                print(f"  • {key}: {value:.4f}")
            else:
                print(f"  • {key}: {value}")
    

    
