  // Inserted after Eras' four detail taps. Zero leaves the Test 06 path alone.
  if (pulse.w > 0.0) {
    float protectHUD = smoothstep(.10, .21, uv.y) * (1 - smoothstep(.84, .96, uv.y));
    float surround = smoothstep(.54, .94, max(abs(d.x), .88 * abs(d.y)));
    float response = protectHUD * surround * crowd * (.18 + .82 * textureDetail);
    float homeUp = club.x, visitor = club.z, home = pulse.z;
    float3 orange = float3(1.0, .3451, .0549);  // designed #ff580e
    float3 local = float3(.83, .80, .73);
    if (pulse.y < 0) {
      uint packed = (uint)(-pulse.y) - 1u;
      orange = float3((packed >> 16) & 255u, (packed >> 8) & 255u, packed & 255u) / 255.0;
      uint awayColor = (uint)(-club.y) - 1u;
      local = float3((awayColor >> 16) & 255u, (awayColor >> 8) & 255u, awayColor & 255u) / 255.0;
    } else {
      visitor = max(visitor, .35 * club.y);
    }
    // ANA-01 06:04. A steady home wash during the hold. The two ribbons
    // themselves light up on measured surfaces in the texture pass.
    float sweep = .75 + .25 * cos(8.0 * uv.y + 3.0 * abs(d.x) - pulse.x);
    float soft = pulse.w > 1.5 ? .58 : 1;
    float3 light = orange * lerp((.045 + soft * .115 * homeUp) * sweep, .045 + soft * .22, home);
    // ANA-01 06:36. Keep the house look. Only a small, subdued edge accent
    // suggests a few visiting fans. The mask does not locate actual seats.
    float2 offset = (uv - float2(.083,.44)) / float2(.048,.095);
    float pocket = 1.0 - smoothstep(.18, 1.0, dot(offset,offset));
    light += local * soft * .025 * pocket * visitor * (1.0 - home);
    // Add light only where the original image has headroom. No full-ice grade.
    return float4(saturate(rgb + (1 - rgb) * light * response * club.w), 1);
  }
