# 公式與常數

這一頁把各章的公式集中在一起，方便做作業時查。每個公式的來由與算例在各章。

!!! danger "先確認長度單位"
    重力一律用 mGal，密度用 g/cm³。**長度有兩套**：簡報與作業一用公里，作業二用公尺。常數差 1000 倍，不要混用。

## 單位

| 量 | 關係 |
| --- | --- |
| 1 Gal | 1 cm/s² = 10⁻² m/s² |
| 1 mGal | 10⁻³ Gal = 10⁻⁵ m/s² |
| 地表的 \(g\) | 約 978,000（赤道）到 983,000（兩極）mGal |
| 1 g/cm³ | 1000 kg/m³ |
| 萬有引力常數 \(G\) | \(6.6743\times10^{-11}\ \text{m}^3/(\text{kg}\cdot\text{s}^2)\) |

## 常數

| 常數 | 長度用公里 | 長度用公尺 | 用在哪個公式 |
| --- | --- | --- | --- |
| \(2G\) | 13.35 | 0.01335 | 斷層階梯 |
| \(2\pi G\) | 41.94 | 0.04194 | 水平圓柱、無限平板、布蓋修正 |
| \(\tfrac{4}{3}\pi G\) | 27.96 | 0.02796 | 球 |

## 重力修正

<p class="unit-note">高程 h 用公尺；ρ 用 g/cm³；φ 是緯度。詳見第 2 章。</p>

| 修正 | 公式 | 加或減 |
| --- | --- | --- |
| 漂移與潮汐 | 漂移率 = (回基站讀數 − 出發讀數) ÷ 經過時間；修正量 = 漂移率 × (該站時間 − 出發時間) | 讀數**減**修正量 |
| 緯度（正常重力） | \(g_n = 978032.677\,(1 + 0.005279041\sin^2\varphi + 0.000023272\sin^4\varphi)\) | **減** \(g_n\) |
| 緯度（短測線的梯度） | 往北每公里增加 \(0.812\,\sin 2\varphi\) mGal | 越北扣越多 |
| 自由空間 | \(\Delta g_F = 0.3086\,h\) | **加** |
| 布蓋（無限平板） | \(\Delta g_B = 2\pi G\rho h = 0.04194\,\rho\,h\) | **減** |
| 布蓋（有限圓盤，半徑 \(R\)） | \(\Delta g_B = 2\pi G\rho\,[\,h + R - \sqrt{R^2+h^2}\,]\) | **減** |
| 地形（一個扇形格） | \(\Delta g_{TC} = \dfrac{2\pi G\rho}{N}\left(R_2 - R_1 + \sqrt{R_1^2+h_d^2} - \sqrt{R_2^2+h_d^2}\right)\) | **加** |

\[
\begin{aligned}
\text{自由空間異常} &= g_{obs} - g_n + 0.3086\,h \\
\text{布蓋異常} &= g_{obs} - g_n + 0.3086\,h - 0.04194\,\rho\,h + \Delta g_{TC}
\end{aligned}
\]

常用的數字：

- 每升高 1 m：自由空間 −0.3086 mGal；1 m 厚的岩層（ρ = 2.67）+0.1120 mGal。
- 自由空間加布蓋，每公尺高程 \(0.3086 - 0.04194\rho\) mGal：ρ = 2.67 時 0.197，ρ = 2.0 時 0.225。
- 1 cm 的高程誤差約造成 0.002 mGal 的誤差。
- 在北緯 25° 附近，往北每 100 m 正常重力增加約 0.06 mGal。

## 簡單形狀

<p class="unit-note">x 是測點位置，x₀ 是物體或斷層的位置，Δρ = 物體 − 圍岩。詳見第 3 章。</p>

| 形狀 | 公式 | 性質 |
| --- | --- | --- |
| 球（3D） | \(\Delta g = \dfrac{4}{3}\pi G\,\Delta\rho\,R^3\,\dfrac{z}{\left[(x-x_0)^2+z^2\right]^{3/2}}\) | 半高半寬 ≈ \(0.77z\) |
| 水平圓柱（2D） | \(\Delta g = 2\pi G\,\Delta\rho\,R^2\,\dfrac{z}{(x-x_0)^2+z^2}\) | 半高半寬 = \(z\) |
| 斷層階梯 | \(\Delta g = 2G\,\Delta\rho\,t\left[\dfrac{\pi}{2} + \arctan\dfrac{x-x_0}{z}\right]\) | 遠處兩側差 \(2\pi G\Delta\rho t\)；落差 25%–75% 的寬度約 \(2z\) |
| 無限平板 | \(\Delta g = 2\pi G\,\Delta\rho\,t\) | 和深度無關 |

- 球與圓柱的 \(z\) 是中心深度；階梯的 \(z\) 是中點深度（兩側界面深度的平均），\(t\) 是落差。
- 階梯的 \(\Delta\rho\)：\(x_0\) 右側（距離增加的方向）被較輕的物質取代時填負，被較重的取代時填正。

## 區域與剩餘異常

\[
\text{布蓋異常} = \text{區域異常} + \text{剩餘異常},\qquad \lambda_c \ge 3\,Z_s\quad\text{（Jung, 1961）}
\]

\(\lambda_c\) 是低通濾波的截止波長，\(Z_s\) 是剩餘異常來源的最大深度。

## 擬合的好壞

\[
\text{RMS} = \sqrt{\frac{1}{N}\sum_{i=1}^{N}\left(d_i^{\,obs} - d_i^{\,cal}\right)^2},\qquad
\chi = \sqrt{\frac{1}{N}\sum_{i=1}^{N}\left(\frac{d_i^{\,obs} - d_i^{\,cal}}{\sigma_i}\right)^{2}}
\]

- χ 約 0.8–1.2 是參考目標；比 3σ 小的單點起伏不必解釋。
- 只有隨機雜訊時，殘差同號最長的一段很少超過 \(\log_2 N + 3\) 站。

## 二維多邊形（Talwani et al., 1959）

\[
\Delta g = 2G\,\Delta\rho \sum_{i=1}^{n} W_i,\qquad
W_i = a_i \sin\phi_i \cos\phi_i \left\{ (\theta_i - \theta_{i+1}) + \tan\phi_i\,
\ln\!\left[\frac{\cos\theta_i\,(\tan\theta_i - \tan\phi_i)}{\cos\theta_{i+1}\,(\tan\theta_{i+1} - \tan\phi_i)}\right] \right\}
\]

符號說明與座標圖見[第 3 章](processing.md)。

## 三維逆推

\[
g_i = \sum_{j=1}^{n} \Delta\rho_j\, G \left(\frac{z_j\,dx\,dy\,dz}{R_j^{3}}\right),\qquad
A\,x = b,\qquad \text{minimize}\ \lVert b - A\,x\rVert_2
\]

## 密度參考值

岩石的密度變化範圍很大，下面是教材裡出現的參考值（g/cm³）。

| 物質或岩性 | 密度 | 出處 |
| --- | --- | --- |
| 空氣 | 0 | |
| 水 | 1.0 | |
| 土壤 | 約 1.9 | Telford et al. (1990) |
| 沖積層 | 1.9 | 台灣西南部（Hsieh, 1970） |
| 砂、礫石 | 約 2.0 | Telford et al. (1990) |
| 林口礫岩 | 2.0 | 台灣西南部（Hsieh, 1970） |
| 黏土 | 約 2.2 | Telford et al. (1990) |
| 古亭坑層（泥岩） | 2.2 | 台灣西南部（Hsieh, 1970） |
| 混凝土 | 約 2.3–2.4 | Telford et al. (1990) |
| 砂岩 | 約 2.35 | Telford et al. (1990) |
| 頁岩 | 約 2.4 | Telford et al. (1990) |
| 晚中新世基盤 | 2.4–2.5 | 台灣西南部（Hsieh, 1970） |
| 石灰岩 | 約 2.55 | Telford et al. (1990) |
| 廬山層 | 2.55 | 台灣西南部（Hsieh, 1970） |
| 安山岩 | 約 2.6 | Telford et al. (1990) |
| 花崗岩 | 約 2.64 | Telford et al. (1990) |
| 地殼平均（常用的布蓋密度） | 2.67 | |
| 玄武岩 | 約 3.0 | Telford et al. (1990) |

作業一請用[作業一的物性表](hw1.md)（那是合成測區的設定值）；作業二請用[近地表物質的密度表](hw2.md)。
