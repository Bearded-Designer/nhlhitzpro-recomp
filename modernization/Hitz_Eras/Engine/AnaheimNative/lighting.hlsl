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
    // Show cues are separate from the two team PA envelopes. Keep the
    // central sheet and HUD outside the moving light masks.
    if (scene.x >= 4.0) {
      float waveA = .5 + .5 * cos(14 * uv.x + 2 * pulse.x + 3.5 * uv.y);
      float waveB = .5 + .5 * cos(24 * uv.y - 3 * pulse.x + abs(d.x) * 4);
      float fan = waveA * waveA * waveB;
      float intro = step(4.5, scene.x);
      float3 accent = lerp(orange, float3(.78,.86,1), .5 * fan * intro);
      light = soft * scene.y * accent * (.24 + .62 * fan + .13 * waveB);
      float lower = 1 - (intro * scene.z * protectHUD * surround * .29 * soft);
      rgb *= lerp(1,lower,crowd);
    }
    rgb = saturate(rgb + (1 - rgb) * light * response * club.w);
    // The optional event tag lives in a compact lower-left inset, with the
    // remaining image untouched. Ctrl+8 removes this layer.
    if (scene.w > 0) {
      float aspect = (src.x * src.w) / max(.001, src.y * src.z);
      float2 cell = float2((uv.x-.034)*aspect, uv.y-.792) * 265;
      if (all(cell>=0) && cell.x < 124 && cell.y < 15) {
        float3 primary = scene.x==3 ? float3(.38,.5,.64) : orange;
        float3 tag = (cell.x < 3 || cell.y > 14) ? primary : float3(.038,.056,.085);
        if (cell.x >= 7 && cell.x < 119 && cell.y >= 4 && cell.y < 11) {
          uint xx = (uint)(cell.x - 7), yy = (uint)(cell.y - 4);
          uint glyph = letters[yy][xx>>5];
          if (((glyph >> (xx & 31)) & 1u) != 0) tag = float3(1,.974,.93);
        }
        rgb = lerp(rgb, tag, .96*scene.w);
      }
    }
    return float4(rgb, 1);
  }
