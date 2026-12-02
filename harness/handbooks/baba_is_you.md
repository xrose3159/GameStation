move(direction=up/down/left/right/wait, {{explicit:observation_id=当前ID, }}advance_ms=100) 发送一次方向/等待回合，不是按住一秒连走多格。格子坐标：上是屏幕上方。wait 也可能推进自动移动物体。规则变化、推动链和危险接触在回合中结算。

混合模式不提供棋盘结构数据；物体、词块、朝向和规则都从截图读取。

混合模式可用 move_sequence(directions=["right","right","down"], step_ms=150, {{explicit:observation_id=当前ID, }}advance_ms=450) 批量执行你已明确选定的动作。step_ms 为每步游戏时间间隔（100..1000毫秒），按60Hz向上量化；advance_ms 必须覆盖整个序列，总长最多5000毫秒、50步。工具按原生按键依次发出，不求解、不寻路、不根据中途局面改变动作；有不确定性时继续单步 move。纯GUI也可用显式按下/释放键的events时间线实现自己的动作序列。序列中的每个实际原生动作照常计数。
