"""Process-isolated cognitive node — wraps a CPU llama model in a separate OS process."""
import multiprocessing as mp
import logging

logger = logging.getLogger("IsolatedNode")


def _model_worker(req_q, res_q, model_path, n_ctx):
    """Runs in a completely isolated OS process with a fresh C++ memory state."""
    import os
    # Block GPU/HIP visibility so ggml-hip.dll doesn't initialize the ROCm
    # runtime in this CPU-only child process.  Without this, each spawned
    # process opens its own HIP context on the GPU, causing driver contention
    # and starving the 14B Prime model of GPU command-queue bandwidth.
    os.environ["HIP_VISIBLE_DEVICES"] = ""
    os.environ["ROCR_VISIBLE_DEVICES"] = "-1"
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    from llama_cpp import Llama
    try:
        llm = Llama(model_path=model_path, n_gpu_layers=0, n_ctx=n_ctx, verbose=False)
        while True:
            task = req_q.get()
            if task is None:  # Poison pill
                break
            prompt, max_tokens, temperature = task
            try:
                res = llm(prompt=prompt, max_tokens=max_tokens, temperature=temperature, stop=["<|im_end|>"])
                res_q.put({"success": True, "text": res["choices"][0]["text"]})
            except Exception as e:
                res_q.put({"success": False, "error": str(e)})
    except Exception as init_err:
        logger.error(f"Failed to initialize isolated model: {init_err}")


class IsolatedCognitiveNode:
    def __init__(self, model_path: str, n_ctx: int = 8192):
        # MUST use 'spawn' to prevent inheriting corrupted GPU/HIP contexts from the main process
        ctx = mp.get_context('spawn')
        self.req_q = ctx.Queue()
        self.res_q = ctx.Queue()
        self.process = ctx.Process(
            target=_model_worker,
            args=(self.req_q, self.res_q, model_path, n_ctx),
            daemon=True,
        )
        self.process.start()

    def generate(self, prompt: str, max_tokens: int, temperature: float) -> str:
        self.req_q.put((prompt, max_tokens, temperature))
        result = self.res_q.get()
        if result.get("success"):
            return result["text"]
        raise RuntimeError(result.get("error", "Unknown error in isolated node"))

    def shutdown(self):
        self.req_q.put(None)
        self.process.join()
