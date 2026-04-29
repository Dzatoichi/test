package model;

import org.graphwalker.java.annotation.Edge;
import org.graphwalker.java.annotation.Model;
import org.graphwalker.java.annotation.Vertex;

@Model(file = "model/CasinoModel.json")
public interface CasinoGameModel {

    // Вершины (состояния)
    @Vertex()
    void v_WaitingForBet();

    @Vertex()
    void v_BetPlaced();

    @Vertex()
    void v_GameRunning();

    @Vertex()
    void v_ResultDeclared();

    // Рёбра (переходы)
    @Edge()
    void e_PlaceBet();

    @Edge()
    void e_GameBet();

    @Edge()
    void e_CancelBet();

    @Edge()
    void e_StartGame();

    @Edge()
    void e_LastGame();

    @Edge()
    void e_ResultToBot();

    // Условия (Guards)
    boolean hasSufficientBalance();
    boolean isWin();
}