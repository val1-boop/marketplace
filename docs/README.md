# Documentación

- `diagramas/arquitectura-aws.png`: arquitectura completa: tu computadora con Flask, la VPC con las dos RDS y sus grupos de
  seguridad, y los servicios administrados (API Gateway, autorizador, Lambdas y DynamoDB), con el flujo de una compra numerado.
- `diagramas/arquitectura-simplificada.png`: la misma arquitectura en cuatro piezas, para explicarla en un minuto.
- `diagramas/modelo-de-datos.png`: tablas de MySQL y PostgreSQL con sus llaves, y las 4 tablas de DynamoDB con sus claves PK/SK.
- `openapi.yaml` y `postman/`: especificación y colección de pruebas del API (las agrega Luis).

Los scripts de las bases de datos están en `../database/`.
