import unittest

from parsing_code.scraper import SNAPSHOT_PATH, scrape


class ScraperSafetyTests(unittest.TestCase):
    def test_refuses_to_overwrite_fixed_snapshot(self) -> None:
        with self.assertRaisesRegex(ValueError, "Refusing to overwrite"):
            scrape(2, 1, SNAPSHOT_PATH)

    def test_rejects_request_delays_below_one_second(self) -> None:
        with self.assertRaisesRegex(ValueError, "at least 1 second"):
            scrape(2, 0.5, SNAPSHOT_PATH.with_name("temporary.csv"))


if __name__ == "__main__":
    unittest.main()
