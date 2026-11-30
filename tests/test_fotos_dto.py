def test_product_dto_keeps_only_valid_photo_names():
    from Interfaces.ProductServiceInterface.ProductDTO import ProductDTO

    raw = {"product_id": "PROD-001", "name": "Teclado", "category": "audio", "price": "10.00", "stock": 1,
           "images": ["a" * 32 + ".png", "../x.png", 7, "b" * 32 + ".exe"]}
    assert ProductDTO.from_api(raw).images == ["a" * 32 + ".png"]
