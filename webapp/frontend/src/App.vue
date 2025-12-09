<template>
  <div id="app">
    <div class="container">
      <h1>Car price predictor 🚗</h1>
      <p class="subtitle">
        Predict the market price of a car using machine learning model
      </p>

      <div v-if="loadingOptions" class="loading">
        <p>Loading form options...</p>
      </div>

      <form v-else @submit.prevent="predictPrice">
        <!-- Basic -->
        <h2 class="section-title">Basic information</h2>
        <div class="form-grid">
          <div class="form-group">
            <label for="make">Make/Brand *</label>
            <v-select
              id="make"
              v-model="formData.make"
              :options="makeOptions"
              label="label"
              :reduce="(option) => option.value"
              placeholder="Search or select make..."
              @option:selected="onMakeSelected"
              required
            />
          </div>

          <div class="form-group">
            <label for="model">Model *</label>
            <v-select
              id="model"
              v-model="formData.model"
              :options="modelOptions"
              label="label"
              :reduce="(option) => option.value"
              placeholder="Search or select model..."
              :disabled="!formData.make"
              @option:selected="onModelSelected"
              required
            />
          </div>

          <div class="form-group">
            <label for="year">Year *</label>
            <input
              id="year"
              v-model.number="formData.year"
              type="number"
              required
              min="1900"
              max="2030"
              placeholder="e.g. 2020"
            />
          </div>

          <div class="form-group">
            <label for="mileage">Mileage (km) *</label>
            <input
              id="mileage"
              v-model.number="formData.mileage"
              type="number"
              required
              min="0"
              placeholder="e.g. 50000"
            />
          </div>

          <div class="form-group">
            <label for="body_type">Body Type *</label>
            <v-select
              id="body_type"
              v-model="formData.body_type"
              :options="bodyTypeOptions"
              placeholder="Search or select body type..."
              required
            />
          </div>

          <div class="form-group">
            <label for="color">Color *</label>
            <v-select
              id="color"
              v-model="formData.color"
              :options="colorOptions"
              placeholder="Search or select color..."
              required
            />
          </div>

          <div class="form-group">
            <label for="door_count">Number of Doors *</label>
            <input
              id="door_count"
              v-model.number="formData.door_count"
              type="number"
              required
              min="2"
              max="6"
              placeholder="e.g. 5"
            />
          </div>

          <div class="form-group">
            <label for="nr_seats">Number of Seats *</label>
            <input
              id="nr_seats"
              v-model.number="formData.nr_seats"
              type="number"
              required
              min="2"
              max="9"
              placeholder="e.g. 5"
            />
          </div>
        </div>

        <!-- Engine -->
        <h2 class="section-title">Engine specifications</h2>
        <div class="form-grid">
          <div class="form-group">
            <label for="engine_capacity">Engine Capacity (cm³) *</label>
            <input
              id="engine_capacity"
              v-model.number="formData.engine_capacity"
              type="number"
              required
              min="0"
              step="1"
              placeholder="e.g. 2000"
            />
          </div>

          <div class="form-group">
            <label for="engine_power">Engine Power (HP) *</label>
            <input
              id="engine_power"
              v-model.number="formData.engine_power"
              type="number"
              required
              min="0"
              step="1"
              placeholder="e.g. 150"
            />
          </div>

          <div class="form-group">
            <label for="fuel_type">Fuel Type *</label>
            <v-select
              id="fuel_type"
              v-model="formData.fuel_type"
              :options="fuelTypeOptions"
              placeholder="Search or select fuel type..."
              required
            />
          </div>

          <div class="form-group">
            <label for="gearbox">Gearbox *</label>
            <v-select
              id="gearbox"
              v-model="formData.gearbox"
              :options="gearboxOptions"
              placeholder="Search or select gearbox..."
              required
            />
          </div>
        </div>

        <!-- Equipment -->
        <div class="equipment-section">
          <h2 class="section-title">Equipment (optional)</h2>
          <div class="equipment-grid">
            <div class="checkbox-group">
              <input
                id="bluetooth_interface"
                v-model="formData.bluetooth_interface"
                type="checkbox"
              />
              <label for="bluetooth_interface">Bluetooth interface</label>
            </div>

            <div class="checkbox-group">
              <input id="radio" v-model="formData.radio" type="checkbox" />
              <label for="radio">Radio</label>
            </div>

            <div class="checkbox-group">
              <input
                id="hands_free_system"
                v-model="formData.hands_free_system"
                type="checkbox"
              />
              <label for="hands_free_system">Hands-free system</label>
            </div>

            <div class="checkbox-group">
              <input id="usb_in" v-model="formData.usb_in" type="checkbox" />
              <label for="usb_in">USB input</label>
            </div>

            <div class="checkbox-group">
              <input
                id="sport_seats_front"
                v-model="formData.sport_seats_front"
                type="checkbox"
              />
              <label for="sport_seats_front">Sport seats front</label>
            </div>

            <div class="checkbox-group">
              <input
                id="leather_steering_wheel"
                v-model="formData.leather_steering_wheel"
                type="checkbox"
              />
              <label for="leather_steering_wheel">Leather steering wheel</label>
            </div>

            <div class="checkbox-group">
              <input
                id="rain_sensor"
                v-model="formData.rain_sensor"
                type="checkbox"
              />
              <label for="rain_sensor">Rain sensor</label>
            </div>

            <div class="checkbox-group">
              <input
                id="power_windows_front"
                v-model="formData.power_windows_front"
                type="checkbox"
              />
              <label for="power_windows_front">Power windows front</label>
            </div>

            <div class="checkbox-group">
              <input
                id="tinted_rear_windows"
                v-model="formData.tinted_rear_windows"
                type="checkbox"
              />
              <label for="tinted_rear_windows">Tinted rear windows</label>
            </div>

            <div class="checkbox-group">
              <input id="esp" v-model="formData.esp" type="checkbox" />
              <label for="esp">ESP</label>
            </div>

            <div class="checkbox-group">
              <input
                id="power_assisted_brakes"
                v-model="formData.power_assisted_brakes"
                type="checkbox"
              />
              <label for="power_assisted_brakes">Power assisted brakes</label>
            </div>

            <div class="checkbox-group">
              <input
                id="driver_airbag"
                v-model="formData.driver_airbag"
                type="checkbox"
              />
              <label for="driver_airbag">Driver airbag</label>
            </div>

            <div class="checkbox-group">
              <input
                id="passenger_airbag"
                v-model="formData.passenger_airbag"
                type="checkbox"
              />
              <label for="passenger_airbag">Passenger airbag</label>
            </div>

            <div class="checkbox-group">
              <input
                id="head_airbags_front"
                v-model="formData.head_airbags_front"
                type="checkbox"
              />
              <label for="head_airbags_front">Head airbags front</label>
            </div>

            <div class="checkbox-group">
              <input
                id="side_airbag_driver"
                v-model="formData.side_airbag_driver"
                type="checkbox"
              />
              <label for="side_airbag_driver">Side airbag driver</label>
            </div>

            <div class="checkbox-group">
              <input
                id="child_seat_fixation"
                v-model="formData.child_seat_fixation"
                type="checkbox"
              />
              <label for="child_seat_fixation">Child seat fixation</label>
            </div>
          </div>
        </div>

        <button type="submit" class="submit-button" :disabled="loading">
          {{ loading ? "Predicting..." : "Predict price" }}
        </button>
      </form>

      <div v-if="loading" class="loading">
        <p>Processing request...</p>
      </div>

      <div v-if="error" class="error">
        <p><strong>Error:</strong> {{ error }}</p>
      </div>

      <div v-if="result" class="result">
        <h2>Predicted price</h2>
        <div class="price">{{ formattedPrice }} PLN</div>
        <p class="message">{{ result.message }}</p>
      </div>
    </div>
  </div>
</template>

<script>
import axios from "axios";
import vSelect from "vue-select";
import "vue-select/dist/vue-select.css";

const API_URL = import.meta.env.BACKEND_URL || "http://localhost:8000";

export default {
  name: "App",
  components: {
    vSelect,
  },
  data() {
    return {
      loadingOptions: true,
      loading: false,
      error: null,
      result: null,
      options: null,
      formData: {
        // Required fields
        year: null,
        mileage: null,
        engine_capacity: null,
        engine_power: null,
        door_count: null,
        nr_seats: null,
        make: "",
        model: "",
        fuel_type: "",
        gearbox: "",
        body_type: "",
        color: "",
        // Optional equipment (all default to false)
        bluetooth_interface: false,
        radio: false,
        hands_free_system: false,
        usb_in: false,
        sport_seats_front: false,
        leather_steering_wheel: false,
        rain_sensor: false,
        power_windows_front: false,
        tinted_rear_windows: false,
        esp: false,
        power_assisted_brakes: false,
        driver_airbag: false,
        passenger_airbag: false,
        head_airbags_front: false,
        side_airbag_driver: false,
        child_seat_fixation: false,
      },
    };
  },
  computed: {
    formattedPrice() {
      if (!this.result) return "";
      return new Intl.NumberFormat("pl-PL", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      }).format(this.result.predicted_price);
    },
    makeOptions() {
      if (!this.options?.hierarchy_map) return [];
      return this.options.hierarchy_map.map((make) => ({
        value: make.value,
        label: make.label,
      }));
    },
    modelOptions() {
      if (!this.formData.make || !this.options?.hierarchy_map) return [];
      const make = this.options.hierarchy_map.find(
        (m) => m.value === this.formData.make
      );
      if (!make) return [];
      return make.models.map((model) => ({
        value: model.value,
        label: model.label,
      }));
    },
    fuelTypeOptions() {
      if (!this.options?.simple_lists?.fuel_type) return [];
      return [
        ...this.options.simple_lists.fuel_type,
        { value: "", label: "other" },
      ];
    },
    gearboxOptions() {
      if (!this.options?.simple_lists?.gearbox) return [];
      return [
        ...this.options.simple_lists.gearbox,
        { value: "", label: "other" },
      ];
    },
    bodyTypeOptions() {
      if (!this.options?.simple_lists?.body_type) return [];
      return [
        ...this.options.simple_lists.body_type,
        { value: "", label: "other" },
      ];
    },
    colorOptions() {
      if (!this.options?.simple_lists?.color) return [];
      return [
        ...this.options.simple_lists.color,
        { value: "", label: "other" },
      ];
    },
  },
  async mounted() {
    await this.loadOptions();
  },
  methods: {
    async loadOptions() {
      try {
        const response = await axios.get(`${API_URL}/options`);
        this.options = response.data;
        this.loadingOptions = false;
      } catch (err) {
        console.error("Error loading options:", err);
        this.error = "Failed to load form options. Please refresh the page.";
        this.loadingOptions = false;
      }
    },
    onMakeSelected(make) {
      // reset dependent fields when make changes
      this.formData.model = "";
    },
    async predictPrice() {
      this.loading = true;
      this.error = null;
      this.result = null;

      try {
        const requestData = {
          year: this.formData.year,
          mileage: this.formData.mileage,
          engine_capacity: this.formData.engine_capacity,
          engine_power: this.formData.engine_power,
          door_count: this.formData.door_count,
          nr_seats: this.formData.nr_seats,
          make: this.formData.make,
          model: this.formData.model,
          fuel_type: this.formData.fuel_type,
          gearbox: this.formData.gearbox,
          body_type: this.formData.body_type,
          color: this.formData.color,
          bluetooth_interface: this.formData.bluetooth_interface,
          radio: this.formData.radio,
          hands_free_system: this.formData.hands_free_system,
          usb_in: this.formData.usb_in,
          sport_seats_front: this.formData.sport_seats_front,
          leather_steering_wheel: this.formData.leather_steering_wheel,
          rain_sensor: this.formData.rain_sensor,
          power_windows_front: this.formData.power_windows_front,
          tinted_rear_windows: this.formData.tinted_rear_windows,
          esp: this.formData.esp,
          power_assisted_brakes: this.formData.power_assisted_brakes,
          driver_airbag: this.formData.driver_airbag,
          passenger_airbag: this.formData.passenger_airbag,
          head_airbags_front: this.formData.head_airbags_front,
          side_airbag_driver: this.formData.side_airbag_driver,
          child_seat_fixation: this.formData.child_seat_fixation,
        };

        const response = await axios.post(`${API_URL}/predict`, requestData);
        this.result = response.data;
      } catch (err) {
        this.error =
          err.response?.data?.detail || err.message || "An error occurred";
        console.error("Prediction error:", err);
      } finally {
        this.loading = false;
      }
    },
  },
};
</script>
