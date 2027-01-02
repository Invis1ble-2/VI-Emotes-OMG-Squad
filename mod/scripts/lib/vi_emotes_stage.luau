-- VI Emotes: 5-member synchronized stage choreography + built-in Stage Fix-Cam / 6-DoF Freecam (lib/vi_emotes_stage.luau).
--
-- Stage Choreography:
--   Drives macro world-space stage paths (formation swaps > 0.75 m) for both the player and up to 4 partners
--   while vi-emotes-pose.asi plays each member's synced .vian clip (micro groove + real jump height Z).
--
-- Stage Camera / Freecam (works during any active emote; auto-frames 5P stage at 5.4 m front-center):
--   Toggle ON/OFF : F7 (keyboard)  or  D-Pad Right + RS/R3 (controller)
--   Reset front   : R  (keyboard)  or  D-Pad Down  + RS/R3 (controller)
--   Fly (KB)      : W/A/S/D horizontal, Space/Ctrl up/down, Shift boost, Arrows look, Z/C FOV zoom, Q/E roll
--   Fly (Pad)     : Left Stick fly, Right Stick look, RT/LT up/down, RB boost, LB+DPAD_UP/DOWN FOV zoom
return function(vx, E)
    local call, coords, heading, flag, TAG = E.call, E.coords, E.heading, E.flag, E.TAG

    local VK_SHIFT   = 0x10
    local VK_CONTROL = 0x11
    local VK_SPACE   = 0x20
    local VK_LEFT    = 0x25
    local VK_UP      = 0x26
    local VK_RIGHT   = 0x27
    local VK_DOWN    = 0x28
    local VK_A       = 0x41
    local VK_C       = 0x43
    local VK_D       = 0x44
    local VK_E       = 0x45
    local VK_Q       = 0x51
    local VK_R       = 0x52
    local VK_S       = 0x53
    local VK_W       = 0x57
    local VK_Z       = 0x5A
    local VK_F7      = 0x76

    local DEFAULT_CAM_HASH = vise.joaat("DEFAULT_SCRIPTED_CAMERA")
    local ROT_ORDER_ZYX = 2

    -- Binary-verified GTA VI 1.0.2.1 gameplay control hashes suppressed while Stage Freecam is active
    -- so flying/zooming/resetting NEVER leaks into the game (phone, weapon wheel, jump, melee, cover,
    -- crouch, aim/shoot, radio, interact, or underlying camera spin). Pause Menu (Esc/Start) stays free.
    local FREECAM_BLOCK_CONTROLS: { number } = {
        -- Movement (WASD / Left Stick), crouch (Ctrl / LS), jump (Space), sprint (Shift), dive
        0x4D8FB4C1, 0xFDA83190, 0x1F8EEF84, 0xFB56DD5B, 0x5418D8AB, 0x091178D0,
        0xDB096B85, 0x43CDA5B0, 0xD9D0E1C0, 0x8FFC75D6, 0x06052D11,
        -- Cover (Q / RB), reload & melee (R / B), attack (RT), aim (LT), lock-on, enter vehicle, special
        0xDE794E3E, 0xCEE12B50, 0xE30CD707, 0xB2F377E8, 0xCEFD9220,
        0x07CE1E61, 0xF84FA74F, 0xF8982F00, 0xF63A17F9, 0x26A18F47, 0x09A92B8B,
        -- Phone (Up Arrow / DPAD_UP), char wheel, radar, HUD, talk, context/interact (E), radio
        0x4CF871D0, 0x972F8D1E, 0x0F39B3D4, 0xE8342FF2, 0x580C4473,
        0x7DCA9C75, 0xB73BCA77, 0xF19BE385, 0xF6BB7378, 0x424BD2D2, 0x22E0F7E7, 0x9785CE13,
        -- Look behind (C / RS) & gameplay camera look axes (Right Stick / mouse look)
        0x9959A6F0, 0x7DA48D2A, 0xA987235F, 0xD2047988,
        0xC0651D40, 0x8ED92E16, 0x08F8BC6D, 0xA1EB1353, 0x5D4CBC22, 0x1863BE3D,
        0x3C38CE23, 0x18597A71, 0x39CCABD5, 0xA6B769E9, 0x27A5EBC0,
    }

    local function suppress_freecam_game_inputs()
        if vx.WHEEL_BLOCK_WPN then
            for _, h in ipairs(vx.WHEEL_BLOCK_WPN) do
                call("PAD::DISABLE_CONTROL_ACTION", "i32,u32,b->", 0, h, true)
            end
        end
        for _, h in ipairs(FREECAM_BLOCK_CONTROLS) do
            call("PAD::DISABLE_CONTROL_ACTION", "i32,u32,b->", 0, h, false)
        end
    end

    local stage_cache: { [string]: any } = {}
    local function load_stage(name: string?): any
        if type(name) ~= "string" or name == "" then
            return nil
        end
        if stage_cache[name] ~= nil then
            return if stage_cache[name] == false then nil else stage_cache[name]
        end
        local ok, mod = pcall(require, name)
        if ok and type(mod) == "table" and type(mod.roles) == "table" then
            stage_cache[name] = mod
            return mod
        end
        vise.log(TAG .. `stage: failed to load module '{name}': {tostring(mod)}`)
        stage_cache[name] = false
        return nil
    end

    local function eval_role_xy(data, role_idx: number, ct: number): (number, number)
        local arr = data.roles[role_idx]
        if type(arr) ~= "table" then
            return 0.0, 0.0
        end
        local n = tonumber(data.n) or math.floor(#arr / 2)
        if n <= 0 then
            return 0.0, 0.0
        end
        local fps = tonumber(data.fps) or 15.0
        local f = math.clamp(ct * fps, 0.0, n - 1)
        local i0 = math.floor(f)
        local i1 = math.min(i0 + 1, n - 1)
        local a = f - i0
        local b0 = i0 * 2 + 1
        local b1 = i1 * 2 + 1
        local x0 = arr[b0] or 0.0
        local y0 = arr[b0 + 1] or 0.0
        local x1 = arr[b1] or x0
        local y1 = arr[b1 + 1] or y0
        return x0 + (x1 - x0) * a, y0 + (y1 - y0) * a
    end

    local function is_protag_ped(h: string): boolean
        if not vx.PROTAG_MODELS then
            return false
        end
        local ok, m = call("ENTITY::GET_ENTITY_MODEL", "h->u64", h)
        if ok and type(m) == "string" then
            return vx.PROTAG_MODELS[string.upper(m)] == true
        end
        return false
    end

    local function game_timer_ms(): number?
        local ok, gt = call("MISC::GET_GAME_TIMER", "->i32")
        if ok and type(gt) == "number" then
            return gt
        end
        return nil
    end

    local function clip_time(st, emote, data): number
        -- Absolute delta against MISC::GET_GAME_TIMER() captured BEFORE group_start's ~50ms recruitment pass.
        -- Eliminates the +0.8s..+1.0s forward clock drift from vi_emotes.luau's per-frame math.max(dt, dgt)
        -- accumulator AND pauses cleanly in lockstep with vi-emotes-pose.asi during Pause Menu!
        local ct: number
        local gt_now = if st and st.gt_start ~= nil then game_timer_ms() else nil
        if gt_now ~= nil and st.gt_start ~= nil then
            ct = (gt_now - st.gt_start) / 1000.0
        elseif st and st.uptime_start ~= nil and type(vx.uptime) == "number" then
            ct = (vx.uptime :: number) - st.uptime_start
        else
            ct = if E.current_t then E.current_t() else 0.0
        end
        local intro_s = tonumber(data and data.intro_s) or tonumber(emote.intro_s) or 0.0
        local loop_s = tonumber(data and data.loop_s) or tonumber(emote.loop_s) or 0.0
        local loops = (emote.loop ~= false) and (emote.loops ~= false)
        if loops and loop_s > 0.0 and ct >= intro_s + loop_s then
            ct = intro_s + (ct - intro_s) % loop_s
        elseif not loops and (intro_s + loop_s) > 0.0 then
            ct = math.min(ct, intro_s + loop_s)
        end
        return math.max(0.0, ct)
    end

    local function stage_ground_z(st, key: string, wx: number, wy: number, ref_z: number, rh: number): number
        local c = st.gz[key]
        if not c or (wx - c.x) ^ 2 + (wy - c.y) ^ 2 > 0.01 then
            local g = vx.ground_z(wx, wy, ref_z)
            local gz = if g and math.abs(g - (st.oz - rh)) < 1.8 then g else (if c then c.g else (st.oz - rh))
            c = { x = wx, y = wy, g = gz }
            st.gz[key] = c
        end
        return c.g + rh
    end

    -- -----------------------------------------------------------------------
    -- Stage Fix-Cam & 6-DoF Freecam (non-cancelling camera during emotes)
    -- -----------------------------------------------------------------------
    vx.stage_cam_on = false
    local cam_h: number? = nil
    local cam_x, cam_y, cam_z = 0.0, 0.0, 0.0
    local cam_vx, cam_vy, cam_vz = 0.0, 0.0, 0.0
    local cam_pitch, cam_roll, cam_yaw = -3.5, 0.0, 0.0
    local cam_fov = 52.0
    local key_prev: { [number]: boolean } = {}
    local pad_combo_prev = false
    local pad_reset_prev = false
    local cam_block_grace = 0.0
    local last_clk = E.clock()

    local function vk_down(vk: number): boolean
        local ok, r = pcall(vise.input.is_key_down, vk)
        return ok and r == true
    end

    local function vk_just(vk: number): boolean
        local d = vk_down(vk)
        local was = key_prev[vk] == true
        key_prev[vk] = d
        return d and not was
    end

    local function pbtn(name: string): boolean
        local ok, r = pcall(vise.input.pad_is_down, name)
        return ok and r == true
    end

    local function paxis(name: string): number
        local ok, r = pcall(vise.input.pad_axis, name)
        if ok and type(r) == "number" and math.abs(r) > 0.08 then
            return r
        end
        return 0.0
    end

    local function cam_basis(rx_deg: number, rz_deg: number): (number, number, number, number, number, number)
        local rx, rz = math.rad(rx_deg), math.rad(rz_deg)
        local cx, sx = math.cos(rx), math.sin(rx)
        local cz, sz = math.cos(rz), math.sin(rz)
        return -sz * cx, cz * cx, sx, cz, sz, 0.0
    end

    local function compute_front_stage_pose(): (number, number, number, number, number, number, number)
        local st = vx.stage_active
        local ox, oy, oz, fx, fy, dist
        if st then
            ox, oy, oz, fx, fy = st.ox, st.oy, st.oz, st.fx, st.fy
            dist = 5.4
        else
            local okp, ped = pcall(vise.native.call, "PLAYER::PLAYER_PED_ID", "->h")
            if okp and vise.native.handle_valid(ped) then
                local fr = vx.group_frame(ped)
                if fr then
                    ox, oy, oz, fx, fy = fr.px, fr.py, fr.pz, fr.fx, fr.fy
                end
            end
            dist = 3.8
        end
        ox = ox or 0.0; oy = oy or 0.0; oz = oz or 0.0
        fx = fx or 0.0; fy = fy or 1.0
        local cx = ox + fx * dist
        local cy = oy + fy * dist
        local cz = oz + 0.35
        local gz = vx.ground_z(cx, cy, oz)
        if gz and gz + 1.25 > cz and math.abs(gz - oz) < 3.0 then
            cz = gz + 1.25
        end
        -- Camera looks along (-fx, -fy) back toward the dancers
        local yaw_deg = math.deg(math.atan2(fx, -fy))
        return cx, cy, cz, -3.5, 0.0, yaw_deg, 52.0
    end

    local function stage_cam_stop(reason: string?)
        local was_on = vx.stage_cam_on
        vx.stage_cam_on = false
        if was_on then
            cam_block_grace = 0.25
        end
        if cam_h ~= nil then
            local c = cam_h
            cam_h = nil
            call("CAMERA::RENDER_SCRIPT_CAMS", "b,b,i32,b,b,i32->", false, true, 250, true, false, 0)
            local ok_e, ex = call("CAMERA::DOES_CAM_EXIST", "i32->b", c)
            if ok_e and ex then
                call("CAMERA::SET_CAM_ACTIVE", "i32,b->", c, false)
                call("CAMERA::DESTROY_CAM", "i32,b->", c, false)
            end
            call("STREAMING::CLEAR_FOCUS", "->")
            vise.log(TAG .. "stage cam OFF (" .. tostring(reason or "stop") .. ")")
        end
        cam_vx, cam_vy, cam_vz = 0.0, 0.0, 0.0
    end

    local function stage_cam_start()
        if cam_h ~= nil then
            stage_cam_stop("restart")
        end
        cam_x, cam_y, cam_z, cam_pitch, cam_roll, cam_yaw, cam_fov = compute_front_stage_pose()
        local ok_c, c = call(
            "CAMERA::CREATE_CAMERA_WITH_PARAMS",
            "u32,v3,v3,f32,b,i32->i32",
            DEFAULT_CAM_HASH,
            cam_x, cam_y, cam_z,
            math.rad(cam_pitch), math.rad(cam_roll), math.rad(cam_yaw),
            cam_fov, true, ROT_ORDER_ZYX
        )
        if not ok_c or type(c) ~= "number" or c == 0 then
            vise.log(TAG .. "stage cam: CREATE_CAMERA_WITH_PARAMS failed")
            return
        end
        cam_h = c
        vx.stage_cam_on = true
        cam_vx, cam_vy, cam_vz = 0.0, 0.0, 0.0
        call("CAMERA::SET_CAM_ACTIVE", "i32,b->", c, true)
        call("CAMERA::RENDER_SCRIPT_CAMS", "b,b,i32,b,b,i32->", true, true, 250, true, false, 0)
        vise.log(TAG .. string.format("stage cam ON at (%.1f, %.1f, %.1f) yaw=%.0f [F7 / DPAD_RIGHT+R3]", cam_x, cam_y, cam_z, cam_yaw))
    end

    local function stage_cam_tick(dt: number)
        local cur = E.current()
        if not cur then
            if cam_h ~= nil or vx.stage_cam_on then
                stage_cam_stop("emote ended")
            end
            return
        end

        -- Toggle: F7 (keyboard) or D-Pad Right + R3/RS (controller)
        local pad_combo = pbtn("DPAD_RIGHT") and pbtn("RS")
        local pad_toggle = pad_combo and not pad_combo_prev
        pad_combo_prev = pad_combo

        if vk_just(VK_F7) or pad_toggle then
            if vx.stage_cam_on then
                stage_cam_stop("toggled")
            else
                stage_cam_start()
            end
            return
        end

        if not vx.stage_cam_on or cam_h == nil then
            if cam_block_grace > 0.0 then
                cam_block_grace = math.max(0.0, cam_block_grace - dt)
                suppress_freecam_game_inputs()
            end
            return
        end

        -- Block gameplay actions every tick while Freecam is active (Pause Menu & Freecam hardware inputs stay free)
        suppress_freecam_game_inputs()

        local ok_e, ex = call("CAMERA::DOES_CAM_EXIST", "i32->b", cam_h)
        if not ok_e or not ex then
            cam_h = nil
            stage_cam_stop("released by game")
            return
        end

        -- Reset back to front-stage Fix-Cam framing: R (keyboard) or D-Pad Down + R3
        local pad_rst_now = pbtn("DPAD_DOWN") and pbtn("RS")
        local pad_rst = pad_rst_now and not pad_reset_prev
        pad_reset_prev = pad_rst_now
        if vk_just(VK_R) or pad_rst then
            cam_x, cam_y, cam_z, cam_pitch, cam_roll, cam_yaw, cam_fov = compute_front_stage_pose()
            cam_vx, cam_vy, cam_vz = 0.0, 0.0, 0.0
        end

        -- Look: Arrow keys + Controller Right Stick (XInput RY > 0 = Up, RX > 0 = Right)
        local look_spd = 75.0
        local dyaw = -paxis("RX")
        local dpitch = paxis("RY")
        if vk_down(VK_LEFT)  then dyaw += 1.0 end
        if vk_down(VK_RIGHT) then dyaw -= 1.0 end
        if vk_down(VK_UP)    then dpitch += 1.0 end
        if vk_down(VK_DOWN)  then dpitch -= 1.0 end
        cam_yaw = (cam_yaw + dyaw * look_spd * dt) % 360.0
        cam_pitch = math.clamp(cam_pitch + dpitch * look_spd * dt, -85.0, 85.0)

        -- Roll (Q/E) & FOV Zoom (Z/C or LB + DPAD_UP/DOWN)
        if vk_down(VK_Q) then cam_roll = math.clamp(cam_roll - 50.0 * dt, -60.0, 60.0) end
        if vk_down(VK_E) then cam_roll = math.clamp(cam_roll + 50.0 * dt, -60.0, 60.0) end
        if vk_down(VK_Z) or (pbtn("LB") and pbtn("DPAD_UP")) then
            cam_fov = math.clamp(cam_fov - 32.0 * dt, 18.0, 100.0)
        end
        if vk_down(VK_C) or (pbtn("LB") and pbtn("DPAD_DOWN")) then
            cam_fov = math.clamp(cam_fov + 32.0 * dt, 18.0, 100.0)
        end

        -- 6-DoF Fly: WASD + Space/Ctrl + Shift boost  |  Left Stick (LY > 0 = Forward) + RT/LT + RB boost
        local fx, fy, fz, rx, ry, rz = cam_basis(cam_pitch, cam_yaw)
        local mf = paxis("LY")
        local mr = paxis("LX")
        local mu = math.max(0.0, paxis("RT")) - math.max(0.0, paxis("LT"))
        if vk_down(VK_W) then mf += 1.0 end
        if vk_down(VK_S) then mf -= 1.0 end
        if vk_down(VK_D) then mr += 1.0 end
        if vk_down(VK_A) then mr -= 1.0 end
        if vk_down(VK_SPACE) then mu += 1.0 end
        if vk_down(VK_CONTROL) then mu -= 1.0 end

        local spd = 4.5
        if vk_down(VK_SHIFT) or pbtn("RB") then
            spd = 13.5
        end
        local tvx = (fx * mf + rx * mr) * spd
        local tvy = (fy * mf + ry * mr) * spd
        local tvz = (fz * mf + rz * mr + mu) * spd
        local alpha = math.clamp(1.0 - math.exp(-10.0 * dt), 0.0, 1.0)
        cam_vx += (tvx - cam_vx) * alpha
        cam_vy += (tvy - cam_vy) * alpha
        cam_vz += (tvz - cam_vz) * alpha
        cam_x += cam_vx * dt
        cam_y += cam_vy * dt
        cam_z += cam_vz * dt

        local c = cam_h :: number
        call("CAMERA::SET_CAM_COORD", "i32,v3,b->", c, cam_x, cam_y, cam_z, false)
        call("CAMERA::SET_CAM_ROT", "i32,v3,i32,b->", c, math.rad(cam_pitch), math.rad(cam_roll), math.rad(cam_yaw), ROT_ORDER_ZYX, false)
        call("CAMERA::SET_CAM_FOV", "i32,f32->", c, cam_fov)
    end

    -- -----------------------------------------------------------------------
    -- Stage Choreography Engine
    -- -----------------------------------------------------------------------
    vx.stage_active = nil
    local scanning_stage_emote = nil

    local orig_group_candidates = vx.group_candidates
    function vx.group_candidates(ped: string, px: number, py: number, pz: number)
        local em = scanning_stage_emote or (vx.stage_active and vx.stage_active.emote) or E.current()
        local sname = if em and em.group then em.group.stage else nil
        if type(sname) ~= "string" or sname == "" then
            return orig_group_candidates(ped, px, py, pz)
        end
        local data = load_stage(sname)
        local rad = (em.group and tonumber(em.group.radius)) or (data and tonumber(data.radius)) or 15.0
        local prev_conga = vx.conga_emote
        local prev_crad = vx.CONGA_RADIUS
        vx.conga_emote = em
        vx.CONGA_RADIUS = rad
        local cands = orig_group_candidates(ped, px, py, pz)
        vx.conga_emote = prev_conga
        vx.CONGA_RADIUS = prev_crad
        if #cands > 1 then
            for i = 2, #cands do
                if is_protag_ped(cands[i].h) then
                    local hero = table.remove(cands, i)
                    table.insert(cands, 1, hero)
                    break
                end
            end
        end
        return cands
    end

    local orig_group_release = vx.group_release
    function vx.group_release()
        stage_cam_stop("group_release")
        local st = vx.stage_active
        vx.stage_active = nil
        if st and st.player_frozen and st.ped then
            call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", st.ped, false)
            call("ENTITY::SET_ENTITY_VELOCITY", "h,v3->", st.ped, 0.0, 0.0, 0.0)
        end
        orig_group_release()
    end

    local orig_group_start = vx.group_start
    function vx.group_start(ped: string, emote)
        local sname = if emote and emote.group then emote.group.stage else nil
        if type(sname) ~= "string" or sname == "" then
            return orig_group_start(ped, emote)
        end
        local data = load_stage(sname)
        if not data then
            return orig_group_start(ped, emote)
        end
        local fr = vx.group_frame(ped)
        if not fr then
            return orig_group_start(ped, emote)
        end
        local g0 = vx.ground_z(fr.px, fr.py, fr.pz)
        local prh = if g0 and (fr.pz - g0) > 0.6 and (fr.pz - g0) < 1.4 then (fr.pz - g0) else 1.0

        -- Capture exact t=0 BEFORE orig_group_start's ~50ms NPC scan/teleport hitch, right after
        -- do_play() triggered pose_play() so macro stage XY stays phase-locked (<5ms) to .vian bones!
        local gt_start = game_timer_ms()
        local uptime_start = if type(vx.uptime) == "number" then (vx.uptime :: number) else nil

        scanning_stage_emote = emote
        orig_group_start(ped, emote)
        scanning_stage_emote = nil

        local st = {
            emote = emote,
            ped = ped,
            data = data,
            gt_start = gt_start,
            uptime_start = uptime_start,
            clock_logged = false,
            ox = fr.px,
            oy = fr.py,
            oz = fr.pz,
            hd = fr.hd,
            fx = fr.fx,
            fy = fr.fy,
            rx = fr.rx,
            ry = fr.ry,
            player_rh = prh,
            player_frozen = false,
            move_player = data.move_player ~= false,
            gz = {},
        }
        if st.move_player then
            call("ENTITY::SET_ENTITY_VELOCITY", "h,v3->", ped, 0.0, 0.0, 0.0)
            call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", ped, true)
            st.player_frozen = true
        end
        for _, h in ipairs(vx.partner_list) do
            local p = vx.partners[h]
            if p then
                p.frozen = true
                p.freeze_at = math.huge
                call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", h, true)
            end
        end
        vx.stage_active = st
        vise.log(TAG .. string.format("stage '%s' active: %d/4 partner(s) recruited (radius=%.0fm)",
            sname, #vx.partner_list, tonumber(data.radius) or 15.0))
    end

    local function stage_tick()
        local st = vx.stage_active
        if not st then
            return
        end
        local cur = E.current()
        if cur ~= st.emote then
            vx.group_release()
            return
        end
        local ped = st.ped
        local data = st.data
        local ct = clip_time(st, st.emote, data)
        if not st.clock_logged and ct >= 10.0 then
            st.clock_logged = true
            local legacy_t = if E.current_t then E.current_t() else -1.0
            local up_t = if st.uptime_start ~= nil and type(vx.uptime) == "number" then ((vx.uptime :: number) - st.uptime_start) else -1.0
            vise.log(TAG .. string.format("stage clock check: stage_ct=%.3fs | uptime=%.3fs | legacy_current_t=%.3fs (drift avoided=%+.3fs)",
                ct, up_t, legacy_t, legacy_t - ct))
        end

        if st.move_player and ped then
            local dx, dy = eval_role_xy(data, 0, ct)
            local wx = st.ox + st.rx * dx + st.fx * dy
            local wy = st.oy + st.ry * dx + st.fy * dy
            local wz = stage_ground_z(st, "player", wx, wy, st.oz, st.player_rh)
            if not st.player_frozen then
                call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", ped, true)
                st.player_frozen = true
            end
            call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", ped, wx, wy, wz, false, false, false, 0.0)
            call("ENTITY::SET_ENTITY_HEADING", "h,f32->", ped, st.hd)
        end

        for _, h in ipairs(vx.partner_list) do
            local p = vx.partners[h]
            if p then
                local dx, dy = eval_role_xy(data, p.role, ct)
                local wx = st.ox + st.rx * dx + st.fx * dy
                local wy = st.oy + st.ry * dx + st.fy * dy
                local rh = p.rh or st.player_rh
                local wz = stage_ground_z(st, h, wx, wy, st.oz, rh)
                if not p.frozen then
                    call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", h, true)
                    p.frozen = true
                    p.freeze_at = math.huge
                end
                p.tx, p.ty, p.tz = wx, wy, wz
                p.heading = st.hd
                call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", h, wx, wy, wz, false, false, false, 0.0)
                call("ENTITY::SET_ENTITY_HEADING", "h,f32->", h, st.hd)
            end
        end
    end

    local orig_conga_tick = vx.conga_tick
    function vx.conga_tick()
        orig_conga_tick()
        local now = E.clock()
        local dt = math.clamp(now - last_clk, 0.001, 0.1)
        last_clk = now
        if vx.stage_active then
            stage_tick()
        end
        stage_cam_tick(dt)
    end
end
