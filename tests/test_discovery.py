import unittest
from unittest.mock import patch
from movie_search import search_movies, movie_details
from recommendations import recommend_movie


class DiscoveryTests(unittest.TestCase):
    @patch("movie_search._get", return_value=None)
    def test_local_search(self, _):
        rows = [{"id": "tmdb:1", "title": "Arrival"}, {"id": "tmdb:2", "title": "Alien"}]
        self.assertEqual([r["title"] for r in search_movies("arriv", local_movies=rows, allow_wiki=False)], ["Arrival"])

    @patch("movie_search._get", return_value={"results": [{"id": 1, "title": "Arrival", "release_date": "2016-11-10"}]})
    def test_live_search_shape(self, _):
        result = search_movies("Arrival")
        self.assertEqual(result[0]["id"], "tmdb:1")
        self.assertEqual(result[0]["year"], "2016")

    def test_invalid_id(self):
        self.assertIsNone(movie_details("invalid"))

    @patch("recommendations._details", return_value=None)
    def test_offline_recommendations(self, _):
        result = recommend_movie({"id": "tmdb:389"}, limit=5)
        self.assertTrue(result)
        self.assertLessEqual(len(result), 5)
        self.assertTrue(all(r["id"] != "tmdb:389" and r["letterboxd_rank"] > 0 for r in result))

    def test_zero_limit(self):
        self.assertEqual(recommend_movie({}, limit=0), [])


if __name__ == "__main__":
    unittest.main()


class PosterTests(unittest.TestCase):
    def test_verified_poster_preferred(self):
        from catalog_data import enrich_movie
        movie = enrich_movie({"id": "tmdb:14537", "title": "Harakiri"})
        self.assertTrue(movie["poster_url"].startswith("https://m.media-amazon.com/"))
        self.assertEqual(movie["title"], "Harakiri")
