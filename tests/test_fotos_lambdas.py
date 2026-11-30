"""Fotos del producto en las Lambdas."""
import pytest

from .test_lambdas import USER_A, VALID, call, env  # noqa: F401  (env es un fixture de pytest)

IMG_A = "a" * 32 + ".png"
IMG_B = "b" * 32 + ".jpg"


def test_create_and_update_keep_the_photo_list(env):  # noqa: F811
    _, lambdas = env
    payload = {**VALID, "images": [IMG_A, IMG_B]}
    status, body = call(lambdas, "lambdaCreateProduct", "POST", "/products", USER_A, payload)
    assert status == 201 and body["producto"]["images"] == [IMG_A, IMG_B]
    pid = body["producto"]["product_id"]
    status, body = call(lambdas, "lambdaUpdateProduct", "PUT", f"/products/{pid}", USER_A,
                        {**VALID, "action": "update", "expected_version": 1, "images": [IMG_B]}, pid=pid)
    assert status == 200 and body["producto"]["images"] == [IMG_B]


@pytest.mark.parametrize("images", [["../../x.png"], ["a" * 32 + ".exe"], ["A" * 32 + ".png"], [IMG_A, IMG_A],
                                    [f"{n:032x}.png" for n in range(6)], "no-es-lista", [123]])
def test_create_rejects_bad_image_lists(env, images):  # noqa: F811
    _, lambdas = env
    status, _ = call(lambdas, "lambdaCreateProduct", "POST", "/products", USER_A, {**VALID, "images": images})
    assert status == 400
