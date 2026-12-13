import argparse
from datasets import load_dataset
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import DPOConfig, DPOTrainer, SFTConfig, SFTTrainer


def run_sft(model_name: str, train_file: str, out_dir: str) -> None:
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(model_name, torch_dtype="auto", device_map="auto")
    ds = load_dataset("json", data_files=train_file)["train"]
    peft_cfg = LoraConfig(
        r=16,
        lora_alpha=32,
        lora_dropout=0.05,
        target_modules=["q_proj", "v_proj"],
        task_type="CAUSAL_LM",
    )
    trainer = SFTTrainer(
        model=model,
        processing_class=tokenizer,
        train_dataset=ds,
        peft_config=peft_cfg,
        args=SFTConfig(
            output_dir=out_dir,
            num_train_epochs=2,
            per_device_train_batch_size=4,
            learning_rate=2e-4,
            bf16=True,
        ),
    )
    trainer.train()
    trainer.save_model(f"{out_dir}/lora")


def run_dpo(model_name: str, pref_file: str, out_dir: str) -> None:
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(model_name, torch_dtype="auto", device_map="auto")
    ds = load_dataset("json", data_files=pref_file)["train"]
    trainer = DPOTrainer(
        model=model,
        processing_class=tokenizer,
        train_dataset=ds,
        args=DPOConfig(
            output_dir=out_dir,
            per_device_train_batch_size=2,
            learning_rate=5e-5,
            bf16=True,
        ),
    )
    trainer.train()
    trainer.save_model(f"{out_dir}/dpo")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["sft", "dpo"], default="sft")
    parser.add_argument("--model", required=True)
    parser.add_argument("--data", required=True)
    parser.add_argument("--out", default="out-gpu")
    args = parser.parse_args()
    if args.mode == "sft":
        run_sft(args.model, args.data, args.out)
    else:
        run_dpo(args.model, args.data, args.out)
