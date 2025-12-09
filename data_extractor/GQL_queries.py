from urllib.parse import unquote
import re
import logging

from gql import Client, gql
from gql.transport.aiohttp import AIOHTTPTransport
import redis

from config import HEADERS
from data_classes import CarListing


class ListingQuery:
    def __init__(self):
        self._with_redis = False
        self.redis_client = None
        self._redis_id_lookup_key = "cars_ids_set"
        self._redis_current_page_key = "cars_current_page"
        self.endpoint = "https://www.otomoto.pl/graphql"
        self._variables = {}
        self._query = None
        self._set_query()
        logging.getLogger("gql.transport.aiohttp").setLevel(logging.WARNING)

    def enable_redis(self, host="localhost", port=6379, db=0):
        self._with_redis = True
        self.redis_client = redis.Redis(
            host=host, port=port, password="QazWsx!23", decode_responses=True
        )
        logging.debug("Redis enabled for state management and ID tracking.")
        self.load_query_state()

    def save_state(self):
        # Save current state (page) to Redis
        if self._with_redis:
            self.redis_client.set(self._redis_current_page_key, self._variables["page"])
            logging.debug(f"Saved current page {self._variables['page']} to Redis.")

    def reset_to_start(self):
        if self._with_redis:
            self._variables["page"] = 0

    def load_query_state(self):
        if not self._with_redis:
            self._variables = self.get_default_variables()
            self._variables["page"] = 1
            return

        if self.redis_client.exists(self._redis_id_lookup_key):
            self._variables["page"] = (
                int(self.redis_client.get(self._redis_current_page_key)) + 1
            )
            logging.info(f"Resuming from page {self._variables['page']}")
        else:
            logging.debug("No previous state found in Redis. Starting fresh...")
            self._variables = self.get_default_variables()
            self._variables["page"] = 1
            self.redis_client.delete(self._redis_id_lookup_key)
            self.redis_client.delete(self._redis_current_page_key)

    def _serialize_data(self, data: dict):
        return [
            CarListing.from_dict(car["node"]) for car in data["advertSearch"]["edges"]
        ]

    def _perform_query(self):
        transport = AIOHTTPTransport(url=self.endpoint, headers=HEADERS, ssl=False)
        client = Client(transport=transport)
        try:
            return client.execute(self._query, variable_values=self._variables)
        except Exception as exc:
            logging.exception(exc)

    def get_data(self):
        data = self._perform_query()
        logging.debug(
            f"Fetched page {self._variables['page']} with {len(data.get('advertSearch', {}).get('edges', []))} listings."
        )
        if "error" not in data.keys():
            # Save current state (page) to Redis
            if self._with_redis:
                self.redis_client.set(
                    self._redis_current_page_key, self._variables["page"]
                )
        else:
            logging.error(f"Error fetching data: {data['error']}")
            return []

        for car in self._serialize_data(data):
            logging.debug(car)
            # if car does not exist in redis set, add it and yield
            if not self._with_redis or self.redis_client.sadd(
                self._redis_id_lookup_key, car.url
            ):
                yield car

    def get_query(self):
        return self._query

    def set_variables(self, variables: dict):
        self._variables = variables

    def get_variables(self):
        return self._variables

    def _set_query(self):
        self._query = gql("""
            query listingScreen($after: ID, $experiments: [Experiment!], $filters: [AdvertSearchFilterInput!], $includePriceEvaluation: Boolean!, $itemsPerPage: Int, $page: Int, $parameters: [String!], $searchTerms: [String!], $sortBy: String, $maxAge: Int) {
              advertSearch(criteria: {searchTerms: $searchTerms, filters: $filters}, sortBy: $sortBy, page: $page, after: $after, itemsPerPage: $itemsPerPage, maxAge: $maxAge, experiments: $experiments) {
                ...advertSearchFields
              }
            }
            fragment advertSearchFields on AdvertSearchOutput {
              url
              sortedBy
              locationCriteriaChanged
              subscriptionKey
              totalCount
              appliedLocation {
                city {
                  name
                  id
                  canonical
                }
                subregion {
                  name
                  id
                  canonical
                }
                region {
                  name
                  id
                  canonical
                }
                latitude
                longitude
                mapConfiguration {
                  zoom
                }
              }
              pageInfo {
                pageSize
                currentOffset
              }
              latestAdId
              edges {
                node {
                  ...advertFields
                }
              }
            }
            fragment advertFields on Advert {
              id
              title
              createdAt
              shortDescription
              url
              badges
              category {
                id
              }
              location {
                city {
                  name
                }
                region {
                  name
                }
              }
              price {
                amount {
                  units
                  nanos
                  value
                  currencyCode
                }
                badges
                grossPrice {
                  value
                  currencyCode
                }
                netPrice {
                  value
                  currencyCode
                }
              }
              parameters(keys: $parameters) {
                key
                displayValue
                label
                value
              }
              priceEvaluation @include(if: $includePriceEvaluation) {
                indicator
              }
            }
        """)

    def get_default_variables(self):
        return {
            "filters": [
                {"name": "order", "value": "created_at_first:desc"},
                {"name": "category_id", "value": "29"},
            ],
            "includeCepik": True,
            "includeFiltersCounters": False,
            "includeNewPromotedAds": False,
            "includePriceEvaluation": True,
            "includePromotedAds": False,
            "includeRatings": False,
            "includeSortOptions": False,
            "includeSuggestedFilters": False,
            # "itemsPerPage": 100,
            "page": 1,
            "parameters": [
                "has_vin",
                "is_imported_car",
                "country_origin",
                "has_registration",
                "make",
                "model",
                "version",
                "generation",
                "year",
                "first_registration_year",
                "mileage",
                "engine_code",
                "engine_capacity",
                "fuel_type",
                "engine_power",
                "gearbox",
                "transmission",
                "extra_urban_consumption",
                "bluetooth_interface",
                "urban_consumption",
                "body_type",
                "co2_emissions",
                "door_count",
                "nr_seats",
                "color",
                "radio",
                "hands_free_system",
                "usb_in",
                "air_conditioning_type",
                "upholstery_type",
                "sport_seats_front",
                "leather_steering_wheel",
                "sports_steering_wheel",
                "steering_wheel_with_radio_operation",
                "rain_sensor",
                "power_windows_front",
                "tinted_rear_windows",
                "cruisecontrol_type",
                "door_mirror_electrically_adjustable_in_general",
                "door_mirrors_heated",
                "automatic_dimlight_activation",
                "led_daytime_running_lights",
                "fog_lamps",
                "tyre_pressure_control",
                "power_steering",
                "alloy_wheels_type",
                "antilock_brake_system",
                "esp",
                "power_assisted_brakes",
                "driver_airbag",
                "passenger_airbag",
                "head_airbags_front",
                "side_airbag_driver",
                "side_airbag_driver_and_passenger",
                "child_seat_fixation",
                "offer_type",
                "show_pir",
            ],
            "promotedInput": {},
            "searchTerms": [],
            "sortBy": "created_at_first:desc",
        }

    @staticmethod
    def _parse_variables(url: str):
        url_base, url_params = url.split("?")
        raw_variables = url_params.split("&")
        var = ListingQuery().get_default_variables()

        # parse variables with filters and sort from url
        for x in raw_variables:
            key, value = x.split("=")
            if key == "search[order]":
                var["sortBy"] = value
                var["filters"].append({"name": "order", "value": value})
            else:
                match = re.match(r"search\[filter(?:[a-z_]+|[a-z_]+:[a-z_]+)\]", key)
                if match:
                    extracted_value = re.search(
                        r"(filter_[a-z_]+(?:[:][a-z_]+)*)", key
                    ).group(1)
                    var["filters"].append({"name": extracted_value, "value": value})
                else:
                    var[key] = value

        return var

    @classmethod
    def from_url(cls, url, with_redis: bool = True):
        url = unquote(url)
        query = cls()
        query.set_variables(cls._parse_variables(url))
        return query

    def __str__(self):
        return f"Query: {self.get_query()}\nVariables: {self.get_variables()}"

    def __repr__(self):
        return self.__str__()

    def __eq__(self, other):
        return (
            self.get_query() == other.get_query()
            and self.get_variables() == other.get_variables()
        )

    def __ne__(self, other):
        return not self.__eq__(other)

    def __hash__(self):
        return hash(self.get_query()) + hash(self.get_variables())

    def __del__(self):
        self.save_state()
