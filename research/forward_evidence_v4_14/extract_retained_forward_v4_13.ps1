& {
    $ErrorActionPreference = 'Stop'
    try {
        function AP-Read([string] $Path) {
            if ($Path.StartsWith('\\')) { throw 'unsafe' }
            $walk = Get-Item -LiteralPath $Path -Force
            while ($null -ne $walk) {
                if ($walk.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'unsafe' }
                if ($walk -is [IO.FileInfo]) { $walk = $walk.Directory } else { $walk = $walk.Parent }
            }
            if ((Get-Item -LiteralPath $Path).Length -gt 16777216) { throw 'oversize' }
            Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        }
        function AP-Sha([string] $Path) {
            $stream = [IO.File]::OpenRead($Path)
            $hash = [Security.Cryptography.SHA256]::Create()
            try { return [BitConverter]::ToString($hash.ComputeHash($stream)).Replace('-','').ToLowerInvariant() }
            finally { $hash.Dispose(); $stream.Dispose() }
        }
        function AP-Stats($Value) {
            $r = [ordered]@{}
            foreach ($key in @('elements','finite','nan','posinf','neginf')) {
                $v = $Value.$key
                if ($null -eq $v -or $v -is [bool] -or $v -is [string] -or [double]$v -lt 0 -or [double]$v -ne [math]::Floor([double]$v)) { throw 'counts' }
                $r[$key] = [long]$v
            }
            if ($r.finite+$r.nan+$r.posinf+$r.neginf -ne $r.elements -or $Value.all_finite -isnot [bool] -or $Value.all_finite -ne ($r.finite -eq $r.elements)) { throw 'counts' }
            $r.all_finite = $Value.all_finite
            $r.shape = @($Value.shape | ForEach-Object {
                if ($_ -is [string] -or [double]$_ -lt 0 -or [double]$_ -ne [math]::Floor([double]$_)) { throw 'shape' }
                [long]$_
            })
            foreach ($key in @('finite_min','finite_max')) {
                $v = $Value.$key
                if ($null -ne $v) {
                    if ($v -is [string] -or $v -is [bool] -or [double]::IsNaN([double]$v) -or [double]::IsInfinity([double]$v)) { throw 'range' }
                    $r[$key] = [double]$v
                } else { $r[$key] = $null }
            }
            $r.dtype = 'unrecognized'
            if ([string]$Value.dtype -cmatch '^torch\.(float16|float32|float64|bfloat16|int64|int32|uint8|bool)$') { $r.dtype = $Value.dtype }
            $r.device = 'unrecognized'
            if ([string]$Value.device -cmatch '^(cpu|cuda:[0-7])$') { $r.device = $Value.device }
            [pscustomobject]$r
        }
        function AP-Name([string] $Name) {
            if ($Name -cmatch '^(lm_head|model\.(embed_tokens|norm|rotary_emb|layers\.(\d|1\d|2[0-7])\.(input_layernorm|post_attention_layernorm|self_attn\.(q_proj|k_proj|v_proj|o_proj)|mlp\.(gate_proj|up_proj|down_proj|act_fn))))$') { return $Name }
            return 'unrecognized_module_redacted'
        }
        function AP-Event($Value) {
            $kind = [string]$Value.kind
            if ($kind -cnotmatch '^(body_module_input|body_module_output|final_hidden_state|lm_logits|head_input|head_input_after_cast|head_linear_output|value_head_output|reward_probabilities|raw_values_returned)$') { throw 'kind' }
            $name = ([string]$Value.stage -creplace '^body\.','' -creplace '\.input$','' -creplace '\.[0-9]+$','')
            $module = AP-Name $name
            $role = 'activation_or_unknown'
            if ($kind -eq 'body_module_input') {
                if ($module -eq 'model.embed_tokens') { $role = 'token_ids' }
                elseif ($module -match '\.self_attn\.o_proj$') { $role = 'attention_context' }
                elseif ($module -match '\.mlp\.down_proj$') { $role = 'gated_mlp_product' }
                elseif ($module -match 'norm$') { $role = 'residual_or_hidden_state' }
                elseif ($module -match '\.mlp\.act_fn$') { $role = 'gate_projection' }
                elseif ($module -ne 'unrecognized_module_redacted') { $role = 'hidden_activation' }
            } elseif ($kind -eq 'body_module_output') {
                if ($module -match '\.q_proj$') { $role = 'query_projection' }
                elseif ($module -match '\.k_proj$') { $role = 'key_projection' }
                elseif ($module -match '\.v_proj$') { $role = 'value_projection' }
                elseif ($module -eq 'model.rotary_emb') { $role = 'rotary_encoding' }
                elseif ($module -ne 'unrecognized_module_redacted') { $role = 'module_activation_output' }
            } else { $module = $kind; $role = $kind }
            [pscustomobject]@{ sequence=[int]$Value.sequence; module=$module; kind=$kind; tensor_role=$role; on_reward_path=($Value.on_reward_path -eq $true); stats=(AP-Stats $Value) }
        }
        function AP-Head($Value) {
            $r = [ordered]@{}
            foreach ($name in @('summary.weight','summary.bias')) {
                $r[$name] = AP-Stats ($Value.PSObject.Properties[$name].Value)
            }
            [pscustomobject]$r
        }
        function AP-Checks($Value) {
            $r = [ordered]@{}
            foreach ($name in @('summary.weight','summary.bias')) {
                $v = $Value.PSObject.Properties[$name].Value
                if ($v -isnot [bool]) { throw 'check' }
                $r[$name] = $v
            }
            [pscustomobject]$r
        }
        $root = Join-Path $env:LOCALAPPDATA 'ArabicPRM\forward-probe-v4-13'
        $claim = AP-Read (Join-Path $root 'execution_claim.json')
        if ([string]$claim.report_id -cnotmatch '^[0-9a-f]{32}$') { throw 'claim' }
        $report = Join-Path (Join-Path $root 'reports') ([string]$claim.report_id)
        $share = AP-Read (Join-Path $report 'execution_share_status.json')
        if ($claim.schema -cne 'arabicprm-forward-probe-claim-v4.13' -or $share.schema -cne 'arabicprm-forward-probe-share-v4.13' -or $share.status -cne 'forward_probe_failed_preserve_claim' -or $claim.plan_sha256 -cne '19766cc8db1b1bc2b3dbeec787c1adc42220ea77f77ba7bd1597bc4b7b4cda93' -or $share.plan_sha256 -cne $claim.plan_sha256 -or $share.release_sha256 -cne '7d53e180418321472b9f32c2b1bbe94369c2163d14251122229dd290a01f39e0' -or $share.reservations_consumed -ne 3 -or $share.operations_dispatched -ne 3 -or $share.ledger_integrity -ne $true) { throw 'identity' }
        $files = @('forward_stages_private.json','quantization_initialization_private.json','head_restoration_private.json','head_after_final_cast_private.json')
        $hashes = [ordered]@{}; $docs = @{}
        foreach ($name in $files) {
            $path = Join-Path $report $name; $docs[$name] = AP-Read $path
            $hashes[$name] = (AP-Sha $path)
        }
        $stage = $docs[$files[0]]
        if ($stage.schema -cne 'arabicprm-private-forward-stages-v4.13' -or $stage.flags.return_probs -ne $true -or $stage.validation.finite_all -ne $share.validation.finite_all -or $stage.validation.unit_interval_all -ne $share.validation.unit_interval_all) { throw 'stage' }
        $events = @($stage.events)
        if ($events.Count -lt 1 -or $events.Count -gt 4096) { throw 'events' }
        $safe = @(for ($i=0; $i -lt $events.Count; $i++) {
            if ($events[$i].sequence -ne $i) { throw 'sequence' }
            AP-Event $events[$i]
        })
        $reward = @($safe | Where-Object { $_.kind -eq 'reward_probabilities' })
        if ($reward.Count -ne 1 -or $reward[0].stats.all_finite -ne $stage.validation.finite_all) { throw 'reward' }
        $bad = @($safe | Where-Object { $_.on_reward_path -and -not $_.stats.all_finite })
        $nan = @($bad | Where-Object { $_.stats.nan -gt 0 })
        $indices = New-Object 'System.Collections.Generic.HashSet[int]'
        foreach ($first in @($bad | Select-Object -First 1) + @($nan | Select-Object -First 1)) {
            for ($j=[math]::Max(0,$first.sequence-5); $j -le [math]::Min($safe.Count-1,$first.sequence+3); $j++) { [void]$indices.Add($j) }
        }
        foreach ($row in $safe) {
            if ($row.kind -notmatch '^body_module_') { [void]$indices.Add($row.sequence) }
        }
        $near = @($safe | Where-Object { $indices.Contains($_.sequence) })
        $quant = $docs[$files[1]]; $qrows = @(); $badQuant=0; $missing=0
        $wanted = @($bad | Select-Object -First 1 | ForEach-Object { $_.module })
        foreach ($row in @($quant.modules_private)) {
            $buffers = [ordered]@{}; $invalid=$false
            foreach ($name in @('absmax','code','offset','nested_absmax')) {
                $v = $null
                if ($null -ne $row.floating_buffers) { $v = $row.floating_buffers.PSObject.Properties[$name] }
                if ($null -ne $v) { $s=AP-Stats $v.Value; $buffers[$name]=$s; if (-not $s.all_finite) { $invalid=$true } }
            }
            if ($row.quant_state_present -isnot [bool]) { throw 'quantization_state' }
            if ($row.quant_state_present -ne $true) { $missing++ }
            if ($invalid) { $badQuant++ }
            $name = AP-Name ([string]$row.module_private)
            if ($invalid -or $row.quant_state_present -ne $true -or $wanted -contains $name -or $qrows.Count -lt 2) {
                $class='unrecognized'; $compute='unrecognized'; $weight='unrecognized'; $type='unrecognized'
                if ([string]$row.class -cmatch '^(Linear4bit|Linear|Embedding4bit)$') { $class=$row.class }
                if ([string]$row.compute_dtype -cmatch '^torch\.(float16|float32|bfloat16)$') { $compute=$row.compute_dtype }
                if ([string]$row.weight_dtype -cmatch '^torch\.(uint8|float16|float32|bfloat16)$') { $weight=$row.weight_dtype }
                if ([string]$row.quant_type -cmatch '^(nf4|fp4)$') { $type=$row.quant_type }
                $nested=$null; if ($row.nested -is [bool]) { $nested=$row.nested }
                $qrows += [pscustomobject]@{module=$name; class=$class; compute_dtype=$compute; weight_dtype=$weight; quant_type=$type; nested=$nested; quant_state_present=($row.quant_state_present -eq $true); floating_buffers=[pscustomobject]$buffers}
            }
        }
        $head = $docs[$files[2]]; $cast = $docs[$files[3]]
        $validation = [ordered]@{}
        foreach ($key in @('finite_all','unit_interval_all','frozen_validation_passes','frozen_range_check_would_be_evaluated')) {
            if ($stage.validation.$key -isnot [bool]) { throw 'validation' }
            $validation[$key]=$stage.validation.$key
        }
        foreach ($name in $files) {
            if ((AP-Sha (Join-Path $report $name)) -cne $hashes[$name]) { throw 'changed' }
        }
        [pscustomobject]@{
            schema='arabicprm-sanitized-retained-numerics-v4.14'; reservations_consumed=3; new_model_operations=0
            input_sha256=[pscustomobject]$hashes; validation=[pscustomobject]$validation
            mask_roles_recorded_by_v4_13=$false; observed_reward_path_nonfinite_events=$bad.Count
            earliest_reward_path_observation=@($bad | Select-Object -First 1); surrounding_events=$near
            heads=[pscustomobject]@{saved=(AP-Head $head.saved_head); restored=(AP-Head $head.after_strict_restoration); restore_equal=(AP-Checks $head.exact_expected_conversion); final_cast=(AP-Head $cast.parameters); final_cast_equal=(AP-Checks $cast.exact_expected_fp16_conversion)}
            quantization=[pscustomobject]@{module_count=@($quant.modules_private).Count; missing_state_count=$missing; nonfinite_buffer_modules=$badQuant; selected_modules=@($qrows | Select-Object -First 12); selected_modules_truncated=($qrows.Count -gt 12)}
            paths_and_raw_tensors_excluded=$true; source_files_changed=$false
        } | ConvertTo-Json -Depth 16
    } catch {
        throw 'Retained evidence is missing, inconsistent, or unsafe to display. No files were changed and no model operation ran.'
    }
}
