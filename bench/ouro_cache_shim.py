"""ouro-fast-infer: documented compatibility shim for Ouro's KV cache.

Problem (reproduced 2026-12-03 on Kaggle T4):

    File ".../modeling_ouro.py", line 597, in forward
        past_key_values = UniversalTransformerCache(max_cache_size)
    File ".../modeling_ouro.py", line 134, in __init__
        self.key_cache: list[Optional[torch.Tensor]] = []
    AttributeError: property 'key_cache' of 'UniversalTransformerCache' object
    has no setter

transformers' `Cache` base class declares `key_cache` / `value_cache` as
read-only properties, so Ouro's subclass cannot assign them in `__init__`.
Any `generate()` call under transformers 4.54.1 crashes; direct `forward()`
with `use_cache=False` is unaffected (which is why fine-tuning works today).

Fix: shadow the base-class properties on `UniversalTransformerCache` with
plain instance-dict properties. No behaviour change beyond allowing the
assignment that the model code already performs. This file is the only
model-code adaptation this repo makes, and it is published so anyone can audit it.

Usage:

    from bench.ouro_cache_shim import patch_ouro_cache
    patch_ouro_cache()          # call AFTER transformers is importable,
                                # BEFORE loading the model
"""

from __future__ import annotations

import sys

SHIMMED_ATTRIBUTES = ("key_cache", "value_cache", "layers", "_seen_tokens",
                      "max_cache_size")


def find_ouro_module():
    """Locate the dynamically loaded `modeling_ouro` module, fail closed."""
    for name, mod in list(sys.modules.items()):
        if not name.endswith("modeling_ouro") or mod is None:
            continue
        if hasattr(mod, "UniversalTransformerCache"):
            return mod
    return None


def _mk_prop(name: str):
    def getter(self):
        return self.__dict__.get(name)

    def setter(self, value):
        self.__dict__[name] = value

    return property(getter, setter)


def patch_ouro_cache(verbose: bool = True) -> bool:
    """Returns True when the shim was applied, False when nothing to do."""
    mod = find_ouro_module()
    if mod is None:
        # The remote module is loaded lazily at from_pretrained time; callers
        # must import transformers and trigger the load first (see ensure()).
        return False
    cls = mod.UniversalTransformerCache
    already = all(
        isinstance(vars(cls).get(a), property) and vars(cls)[a].fset is not None
        for a in SHIMMED_ATTRIBUTES
    )
    if already:
        if verbose:
            print("ouro_cache_shim: already applied")
        return True
    for attr in SHIMMED_ATTRIBUTES:
        setattr(cls, attr, _mk_prop(attr))
    # Validate the exact failing sequence, fail closed on any other error.
    try:
        inst = cls(4)
        inst.key_cache = []
        inst.value_cache = []
        inst.layers = []
        inst._seen_tokens = 0
        inst.max_cache_size = 4
        if inst.key_cache != [] or inst.max_cache_size != 4:
            raise RuntimeError("shim validation failed")
    except Exception as exc:  # pragma: no cover - defensive
        raise RuntimeError("ouro_cache_shim validation failed: %r" % exc)
    if verbose:
        print("ouro_cache_shim: applied and validated")
    return True


def ensure() -> None:
    """Apply the shim, forcing the remote module to load if needed.

    `AutoModelForCausalLM.from_pretrained(trust_remote_code=True)` imports the
    remote module lazily, so we pre-load it with huggingface_hub's cached files
    via transformers' own module loader. When that is not possible, the caller
    can call `patch_ouro_cache()` again right after the model is constructed.
    """
    import importlib
    try:
        mod = importlib.import_module(
            "transformers_modules.ByteDance.Ouro-1.4B-Thinking."
            "3aaa2224253a92ca45cf2e3d427c360e1ef9c93d.modeling_ouro")
        sys.modules.setdefault(mod.__name__, mod)
    except Exception:
        pass
    patch_ouro_cache()


def ensure_ouro_pad_token_id(model_id: str, revision=None) -> None:
    """Publishable workaround for `OuroModel.__init__` reading
    `config.pad_token_id` (modeling_ouro.py:544): it crashes when the field is
    absent. Load the config, inject the eos id when missing, and pass it back
    through from_pretrained so the model code sees a value.

    Call BEFORE from_pretrained; returns the config object to pass as config=.
    """
    from transformers import AutoConfig

    cfg = AutoConfig.from_pretrained(model_id, revision=revision,
                                     trust_remote_code=True)
    if getattr(cfg, "pad_token_id", None) is None:
        cfg.pad_token_id = getattr(cfg, "eos_token_id", None) or 2
    return cfg


def patch_ouro_mask_kwargs(verbose: bool = True) -> bool:
    """Publishable workaround for a transformers-version kwarg rename.

    Reproduced 2026-12-03/04 on Kaggle T4:
        File ".../modeling_ouro.py", line 625, in forward
            "full_attention": create_causal_mask(**mask_kwargs),
        TypeError: create_causal_mask() got an unexpected keyword argument ...

    Ouro's remote modeling code always passes `input_embeds=`. transformers
    4.54.1 accepts `input_embeds`; transformers 5.x renamed the parameter to
    `inputs_embeds` (observed: preinstalled 5.20.2 rejects `input_embeds` with
    "Did you mean: 'inputs_embeds'?"). The wrapper tries the call unchanged
    and, only on that specific TypeError, retries with the other spelling.
    No behaviour change beyond the rename. Returns True when applied (or
    already applied), False when there is no Ouro module / no such reference.
    """
    import functools

    mod = find_ouro_module()
    if mod is None:
        return False
    orig = getattr(mod, "create_causal_mask", None)
    if orig is None:
        return False
    if getattr(orig, "_ouro_kwarg_patched", False):
        return True

    @functools.wraps(orig)
    def wrapped(*args, **kwargs):
        try:
            return orig(*args, **kwargs)
        except TypeError as exc:
            msg = str(exc)
            if "unexpected keyword argument" not in msg:
                raise
            for a, b in (("input_embeds", "inputs_embeds"),
                         ("inputs_embeds", "input_embeds")):
                if a in kwargs:
                    kwargs[b] = kwargs.pop(a)
                    return orig(*args, **kwargs)
            raise

    wrapped._ouro_kwarg_patched = True  # type: ignore[attr-defined]
    mod.create_causal_mask = wrapped
    if verbose:
        print("ouro_cache_shim: mask kwarg patch applied (direction-aware)")
    return True
