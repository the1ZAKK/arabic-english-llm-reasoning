"""Matched condition/length observations around unchanged strict loader/forward.

The exact v4.15 attention component is reused. No new numerical projection,
checkpoint conversion, replacement head or relaxed reward guard is introduced.
All tensor-library imports are lazy, after a separately authorized worker starts.
"""
from pathlib import Path


def engine_class(parent, report, expected_tokenizer):
    import torch
    import forward_diagnostics_v4_13 as diagnostic
    import attention_scores_v4_15 as attention
    check = diagnostic.check; write = diagnostic.write_new
    root = Path(report)

    class Observer(diagnostic.Observer):
        def document(self):
            value = super().document()
            value.update(weights_or_precision_changed=True, checkpoint_weights_changed=False,
                attention_score_arithmetic_changed=True, attention_policy=attention.SPEC,
                head_or_nf4_precision_changed=False)
            return value

    class Engine(parent):
        def head(self, item, prefix):
            result = super().head(item, prefix)
            self.saved_head = result
            return result

        def load_tokenizer(self):
            result = super().load_tokenizer()
            check(result == expected_tokenizer, 'successful_tokenizer_identity_changed')
            return result

        def restore_condition_head(self, model, adapted):
            super().restore_condition_head(model, adapted)
            saved = self.saved_head
            equal = {name: torch.equal(value.detach().cpu().view(torch.uint8),
                saved[name].to(dtype=value.dtype).cpu().view(torch.uint8))
                for name, value in model.v_head.state_dict().items()}
            write(self.condition_report/'head_restoration_private.json', {
                'condition': 'adapter_nf4' if adapted else 'base_nf4',
                'saved_head': {k: diagnostic.tensor_summary(v) for k,v in saved.items()},
                'after_strict_restoration': diagnostic.head_summary(model),
                'exact_expected_conversion': equal})
            check(all(equal.values()), 'strict_matched_head_restoration_mismatch')

        def load_condition(self, adapted):
            check(type(adapted) is bool, 'explicit_condition_required')
            self.condition = 'adapter' if adapted else 'base'
            self.condition_report = root/'conditions'/self.condition
            self.condition_report.mkdir(parents=True, exist_ok=False)
            result = super().load_condition(adapted)
            equal = {name: torch.equal(value.detach().view(torch.uint8),
                self.saved_head[name].to(device=value.device, dtype=value.dtype).view(torch.uint8))
                for name, value in self.model.v_head.state_dict().items()}
            write(self.condition_report/'head_after_final_cast_private.json', {
                'parameters': diagnostic.head_summary(self.model), 'exact_expected_fp16_conversion': equal})
            check(all(equal.values()), 'matched_head_final_cast_mismatch')
            write(self.condition_report/'quantization_initialization_private.json',
                diagnostic.quantization_summary(self.model))
            return result

        def forward(self, length):
            check(length in (32, 1024) and getattr(self,'condition',None) in ('base','adapter'),
                  'fixed_matched_condition_length_required')
            directory = self.condition_report/('forward_'+str(length))
            directory.mkdir(exist_ok=False)
            with attention.Projection(directory), Observer(self.model, directory):
                result = super().forward(length)  # Exact inherited shape/finite/[0,1] guard.
            return dict(result, condition=self.condition, attention_policy=attention.SPEC,
                        matched_input_ids_sha256=result['input_ids_sha256'])
    return Engine
