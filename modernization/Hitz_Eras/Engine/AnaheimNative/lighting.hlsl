  // Inserted after Eras' four detail taps. Zero leaves the Test 06 path alone.
  if (pulse.w > 0.0) {
    float protectHUD = smoothstep(.10, .21, uv.y) * (1 - smoothstep(.84, .96, uv.y));
    float surround = smoothstep(.54, .94, max(abs(d.x), .88 * abs(d.y)));
    float response = protectHUD * surround * crowd * (.18 + .82 * textureDetail);
    float homeUp = club.x, awayUp = club.y, visitor = club.z, home = pulse.z;
    float3 orange = float3(1.0, .3451, .0549);  // #ff580e
    float3 brass = float3(1.0, .725, .356);
    float3 blue = float3(.245, .565, 1.0);
    // Two broad washes travel in opposite directions. In reduced motion the
    // pattern is fixed and only the softer cue intensity changes.
    float bank = 8.0 * uv.y + 3.0 * abs(d.x);
    float sweep = .5 + .5 * cos(bank - pulse.x);
    float counter = .5 + .5 * cos(1.7 * bank + pulse.x);
    float soft = pulse.w > 1.5 ? .58 : 1;
    float3 light = orange * (.045 + soft * (.115 * homeUp + .255 * home)) * (.50 + .50 * sweep);
    light += brass * soft * home * .158 * counter * counter;
    light += blue * soft * (.082 * awayUp + .153 * visitor) * (.55 + .45 * counter);
    if (pulse.y < 0) {
      uint packed = (uint)(-pulse.y) - 1u;
      float3 tint = float3((packed >> 16) & 255u, (packed >> 8) & 255u, packed & 255u) / 255.0;
      float level = .045 + soft * (.115 * homeUp + .255 * home + .082 * awayUp + .153 * visitor);
      light = tint * level * (.50 + .50 * sweep) + lerp(tint, float3(1,1,1), .34) * soft * home * .158 * counter * counter;
    }
    // Add light only where the original image has headroom. Leave ice and
    // centre play untouched, even during a home goal.
    return float4(saturate(rgb + (1 - rgb) * light * response * club.w), 1);
  }
