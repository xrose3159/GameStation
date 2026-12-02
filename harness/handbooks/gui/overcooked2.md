本局是纯 GUI 评测。可操作工具只有 gui_input、observe 和 cancel；没有笔记或历史工具。手册其他段落若提到游戏专用操作名，那只是玩法说明，不是本局可调用接口。
gui_input 必须给 {{explicit:observation_id、}}advance_ms 和 events。每个 event 给 at_ms、keys、buttons，表示从该时刻起完整的按住状态；空数组表示释放。首事件 at_ms=0，后续递增且小于 advance_ms。每次最多推进 5000ms，随后游戏暂停；模型思考不消耗游戏时间。
示例点击：({{explicit:observation_id=当前ID, }}advance_ms=100, events=[{at_ms:0,keys:[],buttons:[1],x:640,y:360},{at_ms:50,keys:[],buttons:[]}])。按钮1左键、2中键、3右键；坐标是完整截图像素。可选wheel为滚轮格数（-10..10），正数向下，负数向上；比如在地图或牌库区域发送wheel=3向下滚动。最后的按住状态会跨回合保留；observe 推进时间时仍保持它，cancel 释放。要重按同一个键，先释放再按；不要假定按键自动重复。

Use gui_input for physical movement and kitchen actions. {{explicit:Use the latest observation_id.}} Supply full held-key states, including explicit releases. Space picks up/drops, left Ctrl works at a counter or throws when appropriate, left Alt dashes, and either Shift switches chefs. WASD/arrows move. There is no automatic navigation, recipe selection, item lookup or cooking macro. Observe screenshots to identify visible orders and stations. Internal game state and scoring evidence are private.

Use advance_ms to choose each simulation window (at most 5000 ms); inference does not advance the kitchen.
