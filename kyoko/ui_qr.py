# kyoko/ui_qr.py — Pure zero-dependency ISO/IEC 18004 QR Code encoder (Byte mode, ECC Level L,
# Versions 1-14) producing real scannable SVG QR codes for magnet URIs and infohashes.

QR_JS = r"""
  /* ---------- Real ISO/IEC 18004 QR Code Generator (Byte Mode, Level L, V1-V14) ---------- */
  window.makeRealQrSvg = (function () {
    var GF_EXP = new Uint8Array(512), GF_LOG = new Uint8Array(256);
    for (var i = 0, x = 1; i < 255; i++) {
      GF_EXP[i] = x; GF_LOG[x] = i;
      x <<= 1; if (x & 0x100) x ^= 0x11d;
    }
    for (var j = 255; j < 512; j++) GF_EXP[j] = GF_EXP[j - 255];
    function gfMul(a, b) { return (a === 0 || b === 0) ? 0 : GF_EXP[GF_LOG[a] + GF_LOG[b]]; }
    function rsGenPoly(deg) {
      var poly = [1];
      for (var d = 0; d < deg; d++) {
        var next = new Array(poly.length + 1).fill(0);
        for (var k = 0; k < poly.length; k++) {
          next[k] ^= poly[k];
          next[k + 1] ^= gfMul(poly[k], GF_EXP[d]);
        }
        poly = next;
      }
      return poly;
    }
    function rsEncode(data, ecLen) {
      var gen = rsGenPoly(ecLen), res = data.slice().concat(new Array(ecLen).fill(0));
      for (var idx = 0; idx < data.length; idx++) {
        var factor = res[idx];
        if (factor !== 0) {
          for (var g = 0; g < gen.length; g++) res[idx + g] ^= gfMul(gen[g], factor);
        }
      }
      return res.slice(data.length);
    }

    // [totalDataCodewords, ecPerBlock, [[numBlocks, dataCodewordsPerBlock], ...], alignPositions]
    var VER_INFO = [
      null,
      [19, 7, [[1, 19]], []],
      [34, 10, [[1, 34]], [6, 18]],
      [55, 15, [[1, 55]], [6, 22]],
      [80, 20, [[1, 80]], [6, 26]],
      [108, 26, [[1, 108]], [6, 30]],
      [136, 18, [[2, 68]], [6, 34]],
      [156, 20, [[2, 78]], [6, 22, 38]],
      [194, 24, [[2, 97]], [6, 24, 42]],
      [232, 30, [[2, 116]], [6, 26, 46]],
      [274, 18, [[2, 68], [2, 69]], [6, 28, 50]],
      [324, 20, [[4, 81]], [6, 30, 54]],
      [370, 24, [[2, 92], [2, 93]], [6, 32, 58]],
      [428, 26, [[4, 107]], [6, 34, 62]],
      [461, 30, [[3, 115], [1, 116]], [6, 26, 46, 66]]
    ];
    var VER_BITS = [0, 0, 0, 0, 0, 0, 0, 0x07c94, 0x085bc, 0x09a99, 0x0a4d3, 0x0bbf6, 0x0c762, 0x0d847, 0x0e60d];
    var FMT_L = [0x77c4, 0x72f3, 0x7daa, 0x789d, 0x662f, 0x6318, 0x6c41, 0x6976];

    function utf8Bytes(str) {
      var out = [], s = String(str || '');
      for (var i = 0; i < s.length; i++) {
        var c = s.charCodeAt(i);
        if (c < 0x80) out.push(c);
        else if (c < 0x800) out.push(0xc0 | (c >> 6), 0x80 | (c & 0x3f));
        else out.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 0x3f), 0x80 | (c & 0x3f));
      }
      return out;
    }

    function encodeQr(text) {
      var bytes = utf8Bytes(text);
      if (bytes.length > 455) bytes = bytes.slice(0, 455);
      var ver = 1;
      for (; ver < VER_INFO.length; ver++) {
        var cap = VER_INFO[ver][0] - (ver < 10 ? 2 : 3);
        if (bytes.length <= cap) break;
      }
      if (ver >= VER_INFO.length) ver = VER_INFO.length - 1;
      var info = VER_INFO[ver], totalData = info[0], ecLen = info[1], groups = info[2], aligns = info[3];
      var bits = [];
      function pushBits(val, len) { for (var b = len - 1; b >= 0; b--) bits.push((val >>> b) & 1); }
      pushBits(4, 4);
      pushBits(bytes.length, ver < 10 ? 8 : 16);
      for (var bi = 0; bi < bytes.length; bi++) pushBits(bytes[bi], 8);
      for (var t = 0; t < 4 && bits.length < totalData * 8; t++) bits.push(0);
      while (bits.length % 8 !== 0) bits.push(0);
      var codewords = [];
      for (var k = 0; k < bits.length; k += 8) {
        var byteVal = 0;
        for (var b = 0; b < 8; b++) byteVal = (byteVal << 1) | bits[k + b];
        codewords.push(byteVal);
      }
      var pad = [0xec, 0x11], pi = 0;
      while (codewords.length < totalData) { codewords.push(pad[pi]); pi ^= 1; }

      var dataBlocks = [], ecBlocks = [], offset = 0, maxD = 0;
      for (var gi = 0; gi < groups.length; gi++) {
        var cnt = groups[gi][0], dLen = groups[gi][1];
        if (dLen > maxD) maxD = dLen;
        for (var c = 0; c < cnt; c++) {
          var blk = codewords.slice(offset, offset + dLen);
          offset += dLen;
          dataBlocks.push(blk);
          ecBlocks.push(rsEncode(blk, ecLen));
        }
      }
      var finalStream = [];
      for (var dIdx = 0; dIdx < maxD; dIdx++) {
        for (var bIdx = 0; bIdx < dataBlocks.length; bIdx++) {
          if (dIdx < dataBlocks[bIdx].length) finalStream.push(dataBlocks[bIdx][dIdx]);
        }
      }
      for (var eIdx = 0; eIdx < ecLen; eIdx++) {
        for (var eb = 0; eb < ecBlocks.length; eb++) finalStream.push(ecBlocks[eb][eIdx]);
      }

      var size = ver * 4 + 17;
      var mod = [], isFn = [];
      for (var r = 0; r < size; r++) {
        mod.push(new Uint8Array(size));
        isFn.push(new Uint8Array(size));
      }
      function setFn(r, c, v) {
        if (r >= 0 && r < size && c >= 0 && c < size) { mod[r][c] = v ? 1 : 0; isFn[r][c] = 1; }
      }
      function drawFinder(ox, oy) {
        for (var dy = -1; dy <= 7; dy++) for (var dx = -1; dx <= 7; dx++) {
          var on = (dx >= 0 && dx <= 6 && dy >= 0 && dy <= 6) &&
            (dx === 0 || dx === 6 || dy === 0 || dy === 6 || (dx >= 2 && dx <= 4 && dy >= 2 && dy <= 4));
          setFn(oy + dy, ox + dx, on);
        }
      }
      drawFinder(0, 0); drawFinder(size - 7, 0); drawFinder(0, size - 7);
      for (var i2 = 8; i2 < size - 8; i2++) { setFn(6, i2, i2 % 2 === 0); setFn(i2, 6, i2 % 2 === 0); }
      for (var a1 = 0; a1 < aligns.length; a1++) {
        for (var a2 = 0; a2 < aligns.length; a2++) {
          var ar = aligns[a1], ac = aligns[a2];
          if (isFn[ar][ac]) continue;
          for (var dy2 = -2; dy2 <= 2; dy2++) for (var dx2 = -2; dx2 <= 2; dx2++) {
            setFn(ar + dy2, ac + dx2, Math.max(Math.abs(dx2), Math.abs(dy2)) !== 1);
          }
        }
      }
      setFn(size - 8, 8, 1);
      for (var f = 0; f < 9; f++) { if (f !== 6) { isFn[8][f] = 1; isFn[f][8] = 1; } }
      for (var f2 = 0; f2 < 8; f2++) { isFn[8][size - 1 - f2] = 1; isFn[size - 1 - f2][8] = 1; }
      if (ver >= 7) {
        var vb = VER_BITS[ver];
        for (var vi = 0; vi < 18; vi++) {
          var bit = (vb >>> vi) & 1;
          var vr = Math.floor(vi / 3), vc = size - 11 + (vi % 3);
          setFn(vr, vc, bit); setFn(vc, vr, bit);
        }
      }

      var bitIdx = 0, totalBits = finalStream.length * 8, up = true;
      for (var col = size - 1; col >= 1; col -= 2) {
        if (col === 6) col = 5;
        for (var step = 0; step < size; step++) {
          var row = up ? (size - 1 - step) : step;
          for (var cc = 0; cc < 2; cc++) {
            var x2 = col - cc;
            if (!isFn[row][x2]) {
              var bitVal = 0;
              if (bitIdx < totalBits) {
                bitVal = (finalStream[bitIdx >> 3] >>> (7 - (bitIdx & 7))) & 1;
                bitIdx++;
              }
              mod[row][x2] = bitVal;
            }
          }
        }
        up = !up;
      }

      function maskCond(m, r, c) {
        if (m === 0) return (r + c) % 2 === 0;
        if (m === 1) return r % 2 === 0;
        if (m === 2) return c % 3 === 0;
        if (m === 3) return (r + c) % 3 === 0;
        if (m === 4) return (Math.floor(r / 2) + Math.floor(c / 3)) % 2 === 0;
        if (m === 5) return ((r * c) % 2 + (r * c) % 3) === 0;
        if (m === 6) return (((r * c) % 2 + (r * c) % 3) % 2) === 0;
        return (((r + c) % 2 + (r * c) % 3) % 2) === 0;
      }
      function writeFmt(grid, m) {
        var fmt = FMT_L[m];
        for (var k2 = 0; k2 < 6; k2++) grid[8][k2] = (fmt >>> (14 - k2)) & 1;
        grid[8][7] = (fmt >>> 8) & 1; grid[8][8] = (fmt >>> 7) & 1; grid[7][8] = (fmt >>> 6) & 1;
        for (var k3 = 0; k3 < 6; k3++) grid[5 - k3][8] = (fmt >>> (5 - k3)) & 1;
        for (var k4 = 0; k4 < 8; k4++) grid[8][size - 1 - k4] = (fmt >>> k4) & 1;
        for (var k5 = 0; k5 < 7; k5++) grid[size - 7 + k5][8] = (fmt >>> (14 - k5)) & 1;
      }
      function penalty(g) {
        var pen = 0, dark = 0;
        for (var r2 = 0; r2 < size; r2++) {
          var runR = 1, runC = 1;
          for (var c2 = 0; c2 < size; c2++) {
            if (g[r2][c2]) dark++;
            if (c2 > 0) {
              if (g[r2][c2] === g[r2][c2 - 1]) runR++; else { if (runR >= 5) pen += runR - 2; runR = 1; }
              if (g[c2][r2] === g[c2 - 1][r2]) runC++; else { if (runC >= 5) pen += runC - 2; runC = 1; }
            }
            if (r2 > 0 && c2 > 0 && g[r2][c2] === g[r2 - 1][c2] && g[r2][c2] === g[r2][c2 - 1] && g[r2][c2] === g[r2 - 1][c2 - 1]) pen += 3;
          }
          if (runR >= 5) pen += runR - 2;
          if (runC >= 5) pen += runC - 2;
        }
        pen += Math.floor(Math.abs(dark * 100 / (size * size) - 50) / 5) * 10;
        return pen;
      }

      var bestGrid = null, bestPen = 1e9;
      for (var m = 0; m < 8; m++) {
        var g = mod.map(function (rowArr) { return new Uint8Array(rowArr); });
        for (var mr = 0; mr < size; mr++) for (var mc = 0; mc < size; mc++) {
          if (!isFn[mr][mc] && maskCond(m, mr, mc)) g[mr][mc] ^= 1;
        }
        writeFmt(g, m);
        var p = penalty(g);
        if (p < bestPen) { bestPen = p; bestGrid = g; }
      }
      return { size: size, grid: bestGrid };
    }

    return function (text) {
      var qr = encodeQr(text || 'kyoko'), s = qr.size, g = qr.grid, pad = 2, paths = [];
      for (var y = 0; y < s; y++) {
        for (var x = 0; x < s; x++) {
          if (g[y][x]) paths.push('M' + (x + pad) + ',' + (y + pad) + 'h1v1h-1z');
        }
      }
      var vb = s + pad * 2;
      return '<svg viewBox="0 0 ' + vb + ' ' + vb + '" shape-rendering="crispEdges" role="img" aria-label="Scannable QR code">' +
        '<rect width="' + vb + '" height="' + vb + '" fill="#ffffff"/>' +
        '<path d="' + paths.join('') + '" fill="#141413"/></svg>';
    };
  })();
"""
