import requests

BASE_URL = "http://localhost:8000"


def test_root():
	res = requests.get(f"{BASE_URL}/")
	print("/ ->", res.status_code, res.json())


def test_health():
	res = requests.get(f"{BASE_URL}/health")
	print("/health ->", res.status_code, res.json())


if __name__ == "__main__":
	test_root()
	test_health()
