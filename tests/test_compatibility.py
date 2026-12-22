import unittest

import main
import services


class CompatibilityTests(unittest.TestCase):
    def test_legacy_exports_reference_service_functions(self):
        self.assertIs(main.getICAO, services.get_icao)
        self.assertIs(main.getPOI, services.get_runway_data)
        self.assertIs(main.getArrivals, services.get_arrivals)


if __name__ == "__main__":
    unittest.main()
