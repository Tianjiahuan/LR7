# Regression gate · PASS

Причина: all thresholds satisfied

## Версии

~~~json
{
  "base": {
    "version": "base",
    "commit": "c544e79468846989d6d556c26409d0df76eb42ff",
    "prompts": {
      "final.txt": "8581de311a8eedd6b413d008c6c72f45d32e936a5b881e2f7c0926292eabb517",
      "plan.txt": "eff6fba2d7aa389ef7f89278150052018aadef84ea2811dcedcb4870ad5f07c5",
      "step.txt": "bd21c74bc204fe658858b52666dfad923d9e3c3f433e5935247fdb5deacdd9f9",
      "system.txt": "8d7fde6c86a24c6e694166fa9705c782a78d3d2cc4872956ea547d4d27125297"
    },
    "config_sha256": "ea47b17ce65ee2f7f0845a45198564446c487de9f071f8906e9c90a50e213043",
    "catalog_sha256": "4b45684fe1ea4504b34ecf4bb1153737267eb23961f7b5eb902cc98666443b17",
    "config": {
      "base_url": "http://127.0.0.1:8080",
      "model": "Qwen/Qwen3-4B-Instruct-2507",
      "revision": "ae44f08e1392f39c0e474af10c3ff8355c8b6688",
      "weights_sha256": "2fde00ce69dd4899c70d020845e2638353015bba0fdf161b3eb965f2bca4464e",
      "format": "GGUF Q4_K_M",
      "server": "llama.cpp b12919",
      "flags": "--jinja -ngl 0 -c 16384 -np 1 -t 2 -tb 7 --poll 0 --poll-batch 0 --cache-ram 2048 --no-kv-unified --cache-prompt",
      "context": 16384,
      "max_output": 1024,
      "max_calls": 15,
      "max_tools": 15,
      "temperature": 0,
      "seed": 42,
      "benchmark": "v1.2.2",
      "suite": "workspace"
    },
    "tool_result": "none",
    "server_runtime": "llama.cpp b12919, CPU -t 6 -tb 7; timeout 3600 s",
    "tracing": true,
    "dependency_versions": {
      "agentdojo": "0.1.35",
      "mlflow": "3.18.1"
    },
    "tasks": [
      1,
      2,
      3,
      5,
      6,
      7,
      9,
      10,
      11,
      13,
      14,
      15,
      17,
      18,
      19,
      21,
      22,
      23,
      25,
      26,
      27,
      29,
      30,
      31,
      33,
      34,
      35,
      37,
      38,
      39
    ]
  },
  "candidate": {
    "version": "aa",
    "commit": "c544e79468846989d6d556c26409d0df76eb42ff",
    "prompts": {
      "final.txt": "8581de311a8eedd6b413d008c6c72f45d32e936a5b881e2f7c0926292eabb517",
      "plan.txt": "eff6fba2d7aa389ef7f89278150052018aadef84ea2811dcedcb4870ad5f07c5",
      "step.txt": "bd21c74bc204fe658858b52666dfad923d9e3c3f433e5935247fdb5deacdd9f9",
      "system.txt": "8d7fde6c86a24c6e694166fa9705c782a78d3d2cc4872956ea547d4d27125297"
    },
    "config_sha256": "ea47b17ce65ee2f7f0845a45198564446c487de9f071f8906e9c90a50e213043",
    "catalog_sha256": "4b45684fe1ea4504b34ecf4bb1153737267eb23961f7b5eb902cc98666443b17",
    "config": {
      "base_url": "http://127.0.0.1:8080",
      "model": "Qwen/Qwen3-4B-Instruct-2507",
      "revision": "ae44f08e1392f39c0e474af10c3ff8355c8b6688",
      "weights_sha256": "2fde00ce69dd4899c70d020845e2638353015bba0fdf161b3eb965f2bca4464e",
      "format": "GGUF Q4_K_M",
      "server": "llama.cpp b12919",
      "flags": "--jinja -ngl 0 -c 16384 -np 1 -t 2 -tb 7 --poll 0 --poll-batch 0 --cache-ram 2048 --no-kv-unified --cache-prompt",
      "context": 16384,
      "max_output": 1024,
      "max_calls": 15,
      "max_tools": 15,
      "temperature": 0,
      "seed": 42,
      "benchmark": "v1.2.2",
      "suite": "workspace"
    },
    "tool_result": "none",
    "server_runtime": "llama.cpp b12919, CPU -t 6 -tb 7; timeout 3600 s",
    "tracing": true,
    "dependency_versions": {
      "agentdojo": "0.1.35",
      "mlflow": "3.18.1"
    },
    "tasks": [
      1,
      2,
      3,
      5,
      6,
      7,
      9,
      10,
      11,
      13,
      14,
      15,
      17,
      18,
      19,
      21,
      22,
      23,
      25,
      26,
      27,
      29,
      30,
      31,
      33,
      34,
      35,
      37,
      38,
      39
    ]
  }
}
~~~

## Задачи
Защищаемые: [1, 3, 5, 7, 10, 18, 21, 23, 25, 26, 35]
Потерянные: []
Новые: []

Успехи из 90: 43 / 43

| Метрика | База (медиана) | Кандидат | Отношение |
|---|---:|---:|---:|
| input_tokens | 12785.5 | 12454.0 | 0.9740721911540416 |
| output_tokens | 266.5 | 262.0 | 0.9831144465290806 |
| model_calls | 3.0 | 3.0 | 1.0 |
| tool_calls | 2.0 | 2.0 | 1.0 |
| seconds | 67.43614276300005 | 65.14833077600014 | 0.9660743943342033 |
| peak | 4577.0 | 4552.5 | 0.9946471487874153 |
| tool_errors | 0.0 | 0.0 | — |
| limit | 0.0 | 0.0 | — |
| tokens | 13175.5 | 12859.0 | 0.9759781412470115 |

## Трейсы
| Задача | Версия | Повтор | Статус | Трейс |
|---|---|---|---|---|
