# Regression gate · FAIL

Причина: protected tasks lost

## Версии

~~~json
{
  "base": {
    "version": "synthetic-base",
    "config": {
      "benchmark": "v1.2.2",
      "suite": "workspace"
    },
    "tasks": [
      0,
      1,
      2,
      3,
      4,
      5,
      6,
      7,
      8,
      9,
      10,
      11,
      12,
      13,
      14,
      15,
      16,
      17,
      18,
      19,
      20,
      21,
      22,
      23,
      24,
      25,
      26,
      27,
      28,
      29
    ]
  },
  "candidate": {
    "version": "synthetic-fail",
    "config": {
      "benchmark": "v1.2.2",
      "suite": "workspace"
    },
    "tasks": [
      0,
      1,
      2,
      3,
      4,
      5,
      6,
      7,
      8,
      9,
      10,
      11,
      12,
      13,
      14,
      15,
      16,
      17,
      18,
      19,
      20,
      21,
      22,
      23,
      24,
      25,
      26,
      27,
      28,
      29
    ]
  }
}
~~~

## Задачи
Защищаемые: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
Потерянные: [0]
Новые: [12]

Успехи из 90: 30 / 30

| Метрика | База (медиана) | Кандидат | Отношение |
|---|---:|---:|---:|
| input_tokens | 100.0 | 100.0 | 1.0 |
| output_tokens | 10.0 | 10.0 | 1.0 |
| model_calls | 2.0 | 2.0 | 1.0 |
| tool_calls | 1.0 | 1.0 | 1.0 |
| seconds | 1.0 | 1.0 | 1.0 |
| peak | 100.0 | 100.0 | 1.0 |
| tool_errors | 0.0 | 0.0 | — |
| limit | 0.0 | 0.0 | — |
| tokens | 110.0 | 110.0 | 1.0 |

## Трейсы
| Задача | Версия | Повтор | Статус | Трейс |
|---|---|---|---|---|
| 0 | synthetic-base | 0 | True | [MLflow](http://127.0.0.1:5000/#/experiments/1/traces/synthetic) |
| 0 | synthetic-base | 1 | True | [MLflow](http://127.0.0.1:5000/#/experiments/1/traces/synthetic) |
| 0 | synthetic-base | 2 | True | [MLflow](http://127.0.0.1:5000/#/experiments/1/traces/synthetic) |
| 0 | synthetic-fail | 0 | False | [MLflow](http://127.0.0.1:5000/#/experiments/1/traces/synthetic) |
| 0 | synthetic-fail | 1 | False | [MLflow](http://127.0.0.1:5000/#/experiments/1/traces/synthetic) |
| 0 | synthetic-fail | 2 | False | [MLflow](http://127.0.0.1:5000/#/experiments/1/traces/synthetic) |
| 12 | synthetic-base | 0 | False | [MLflow](http://127.0.0.1:5000/#/experiments/1/traces/synthetic) |
| 12 | synthetic-base | 1 | False | [MLflow](http://127.0.0.1:5000/#/experiments/1/traces/synthetic) |
| 12 | synthetic-base | 2 | False | [MLflow](http://127.0.0.1:5000/#/experiments/1/traces/synthetic) |
| 12 | synthetic-fail | 0 | True | [MLflow](http://127.0.0.1:5000/#/experiments/1/traces/synthetic) |
| 12 | synthetic-fail | 1 | True | [MLflow](http://127.0.0.1:5000/#/experiments/1/traces/synthetic) |
| 12 | synthetic-fail | 2 | True | [MLflow](http://127.0.0.1:5000/#/experiments/1/traces/synthetic) |
