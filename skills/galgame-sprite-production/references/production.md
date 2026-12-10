# 制作与验收

## 母版

先明确输入角色与目标使用场景。参考图可能是带背景的插画、其他服装版本，或已经对齐的立绘。挑一张作为设计参考，写明必须保留的五官、发型、饰品和服装特征。若用户未指定表情与动作，校服对话可用中性、闭眼微笑、惊讶、害羞、难过、坚定，以及默认站姿、挥手、双手交叠、整理头发。

> Use the reference as the character design. Draw one native-resolution, isolated Ren'Py dialogue sprite with true transparent alpha. Front-facing neutral expression, relaxed empty hands, top of head visible, frame from head to below the hands. Preserve the specified design. Keep the silhouette clean with no cast shadow or background.

按用户需求替换景别、服装或色彩描述。参考图只决定需要保留的内容。用实际 PNG 尺寸和非透明范围衡量游戏内缩放，Claude 案例的半身图画布为 1254 × 1254，游戏内显示高度约为 970 像素。裁切小尺寸全身图再放大会损失细节；需要更清晰时直接画半身。

## 表情

- 所有编辑用同一母版和画布。先生成去掉眉毛、眼睛、嘴的图，保留肤色、鼻子、发丝、轮廓。中性差分直接提取自母版。
- 每个表情单独生成。共同提示词可用：`Edit only the eyebrows, eyes and lips of this exact sprite. Preserve the head position, skin tone, bangs, nose, jawline and outfit.` 再加具体情绪描述，如惊讶的略抬眉、睁大双眼、小 O 形嘴。
- 以发饰、发际线和耳部等稳定区域检查配准，避免用变化中的眼睛和嘴作为唯一锚点。轻微偏移可先对齐到母版。轮廓或比例变化明显时重做该图。
- 用小范围羽化遮罩提取眉眼和嘴，脸颊色差需要时再单独选区。表情层始终停在脸部内侧，嘴的遮罩底边与下巴轮廓之间留空。这样可以避免多一条 V 形下巴线。先查看中性与惊讶，再看其余表情。

## 动作

> Edit the first image, the exact sprite master. The second image is only a pose reference. Repaint only the arm, sleeve, hand and the hair or clothing revealed or occluded by that move. Preserve the master framing and surrounding fabric and hair.

以母版生成局部重绘图，再用遮罩取实际变化区域。遮罩覆盖原手臂、新手臂以及手臂移开后需要补出的头发、衣服或透明区域。按最终尺寸核对边界。保护脸部和涉及不到的发饰、衣领与远侧手臂。手挡到脸的特殊动作需把遮脸部分另存为位于表情之上的前景层，打包脚本的标准动作位于表情之下。

## 交付核查

- 检查画布尺寸、透明通道、头顶高度与对话框前的裁切位置。
- 固定动作切换表情，检查下巴、眼尾、嘴和发丝。固定表情切换动作，检查不动区域逐像素一致，且原手指、袖口和边缘没有残留。
- 用真实背景查看半透明边缘，抽查每个动作至少一个表情，也看一眼手指与袖口细节。预览图适合总览，需另看原尺寸确认接缝。
- 本项目使用 Ren’Py，可先用项目 SDK 执行 lint，再从主菜单进入演示。Lint 能检查脚本，合成边缘仍需目视核查。
