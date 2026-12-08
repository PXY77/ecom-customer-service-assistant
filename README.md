# 电商客服 AI 助手

基于 **Qwen2.5-7B-Instruct** 的电商客服领域模型微调与工程化部署实践，完整走通「数据构建 → LoRA 微调 → 量化导出 → 推理服务 → 接口对接」链路。

## 解决什么问题

通用大模型直接回答电商客服问题会有两类偏差：一是话术偏书面、不像真实客服；二是商品参数与售后政策经常变动，模型容易凭记忆编造。
本项目用**领域微调**对齐客服话术，用**检索兜底**保证政策类问题有据可查。

## 主要工作

1. **数据构建**：把客服对话整理成指令格式（instruction / input / output），划分训练集、验证集与测试集，统一商品参数与售后政策的表达规范。
2. **LoRA 微调**：基于 LLaMA-Factory 对 Qwen2.5-7B 做 LoRA SFT，target 覆盖全部线性层，按显存约束调整 batch size 与梯度累积；共迭代三版（v1/v2/v3），逐版对比训练曲线与测试集表现。
3. **量化与导出**：合并 LoRA 权重后用 llama.cpp 导出 GGUF（Q4_K_M / Q8），供本地演示；线上侧使用 vLLM 起 OpenAI 兼容服务。
4. **服务封装**：Flask 封装 `/chat` 接口，支持流式返回（SSE）、超时与异常兜底，前端可直接调用。
5. **效果评估**：提供基础模型与各版本微调模型的批量推理脚本与打分脚本，输出可对比的 JSONL 结果。

## 目录结构

```
server/            服务端代码（Flask 接口、训练/推理配置、评测脚本）
  configs/         LLaMA-Factory 训练与推理 YAML
  data/            训练集 / 验证集 / 测试集
  predict/         基础模型与各版本微调模型的推理产物（JSONL）
  logs/            训练与推理日志
demo/              本地 GGUF 演示（llama.cpp，含一键启动脚本）
training/          训练曲线与训练结果记录
model/             LoRA adapter 配置（权重未上传）
```

## 技术栈

Python、Qwen2.5-7B-Instruct、LLaMA-Factory、LoRA、vLLM、llama.cpp（GGUF 量化）、Flask、OpenAI 兼容 API

## 关于模型权重

`merged-fp16`（约 15GB）、GGUF（4~8GB 级）与 LoRA 权重文件体积超出 GitHub 限制，**未包含在本仓库**，仅保留 adapter 配置、训练曲线与全部可复现的代码与数据。
复现时把 `server/configs/*.yaml` 里的 `model_name_or_path`、`dataset_dir`、`output_dir` 改成本机路径即可。

## 运行

```bash
pip install -r requirements.txt
# 1) 起推理服务（示例用 vLLM，端口与 server.py 中的 UPSTREAM 保持一致）
python -m vllm.entrypoints.openai.api_server --model /path/to/merged-fp16 --port 24222
# 2) 起业务接口
python server/server.py
```
