from datetime import datetime

from sklearn.base import BaseEstimator, TransformerMixin
import numpy as np


class FeatureEngineeringTransformer(BaseEstimator, TransformerMixin):
    def __init__(self, equipment_cols=None):
        self.equipment_cols = equipment_cols or []

    def fit(self, X, y=None):
        return self

    def transform(self, X, y=None):
        X_transformed = X.copy()

        current_year = datetime.now().year
        X_transformed["car_age"] = current_year - X_transformed["year"]

        X_transformed["mileage_per_year"] = np.where(
            (X_transformed["car_age"] + 1) > 0,
            X_transformed["mileage"] / (X_transformed["car_age"] + 1),
            0,
        )

        existing_equipment = [
            col for col in self.equipment_cols if col in X_transformed.columns
        ]
        if existing_equipment:
            X_transformed[existing_equipment] = X_transformed[
                existing_equipment
            ].fillna(0)
            X_transformed["equipment_count"] = X_transformed[existing_equipment].sum(
                axis=1
            )
        else:
            X_transformed["equipment_count"] = 0

        X_transformed["power_to_capacity_ratio"] = np.where(
            X_transformed["engine_capacity"] > 0,
            X_transformed["engine_power"] / X_transformed["engine_capacity"],
            0,
        )
        X_transformed.replace([np.inf, -np.inf], 0, inplace=True)
        X_transformed["power_to_capacity_ratio"] = X_transformed[
            "power_to_capacity_ratio"
        ].fillna(0)

        premium_brands = [
            "bmw",
            "mercedes-benz",
            "audi",
            "porsche",
            "lexus",
            "volvo",
            "jaguar",
            "land-rover",
            "alfa-romeo",
        ]
        X_transformed["is_premium_brand"] = (
            X_transformed["make"].isin(premium_brands).astype(int)
        )

        def categorize_capacity(capacity):
            if capacity <= 1200:
                return "small"
            elif capacity <= 1600:
                return "medium_small"
            elif capacity <= 2000:
                return "medium_large"
            elif capacity <= 3000:
                return "large"
            else:
                return "very_large"

        X_transformed["engine_capacity_category"] = X_transformed[
            "engine_capacity"
        ].apply(categorize_capacity)

        def categorize_power(power):
            if power < 100:
                return "economy"
            elif power <= 150:
                return "standard"
            elif power <= 250:
                return "performance"
            else:
                return "high_performance"

        X_transformed["power_category"] = X_transformed["engine_power"].apply(
            categorize_power
        )

        X_transformed["car_age_squared"] = X_transformed["car_age"] ** 2

        return X_transformed


class TargetEncoder(BaseEstimator, TransformerMixin):
    def __init__(self, high_card_features):
        self.high_card_features = high_card_features
        self.maps = {}
        self.global_mean = 0

    def fit(self, X, y):
        self.global_mean = y.mean()
        X_temp = X.copy()
        X_temp["target"] = y
        for feature in self.high_card_features:
            if feature in X_temp.columns:
                self.maps[feature] = X_temp.groupby(feature)["target"].mean()
        return self

    def transform(self, X, y=None):
        X_transformed = X.copy()
        for feature in self.high_card_features:
            if feature in X_transformed.columns:
                mapped = X_transformed[feature].map(self.maps.get(feature, {}))
                X_transformed[feature + "_encoded"] = mapped.fillna(self.global_mean)
                X_transformed = X_transformed.drop(columns=[feature])
        return X_transformed
