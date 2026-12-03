import unittest
from unittest.mock import patch
import httpx
from app.main import app


class GeoApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test')
        self.key = patch('app.main.GEO_API_KEY', 'test-service-key')
        self.key.start()

    async def asyncTearDown(self):
        self.key.stop()
        await self.client.aclose()

    async def test_health_public_distance_protected(self):
        self.assertEqual((await self.client.get('/health')).status_code, 200)
        response = await self.client.post('/api/v1/distance', json={})
        self.assertEqual(response.status_code, 401)

    async def test_distance_and_fallback(self):
        body = {'origin': {'lat':14.6,'lon':121}, 'destination': {'lat':14.61,'lon':121.01}}
        for route in [2.5, None]:
            with patch('app.main._osrm_route_km', return_value=route):
                response = await self.client.post('/api/v1/distance', json=body, headers={'x-geo-api-key':'test-service-key'})
                self.assertEqual(response.status_code,200)
                self.assertIn('osrm' if route else 'haversine', response.text)

    async def test_invalid_coordinates_rejected(self):
        response = await self.client.post('/api/v1/distance', json={'origin':{'lat':999,'lon':121},'destination':{'lat':14,'lon':121}},headers={'x-geo-api-key':'test-service-key'})
        self.assertEqual(response.status_code,422)


if __name__ == '__main__':
    unittest.main()
