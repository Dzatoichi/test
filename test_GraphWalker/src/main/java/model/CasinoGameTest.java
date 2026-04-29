package model;

import org.graphwalker.core.machine.ExecutionContext;
import org.graphwalker.java.annotation.GraphWalker;
import org.junit.Assert;

@GraphWalker(value = "random(edge_coverage(100))", start = "v_WaitingForBet")
public class CasinoGameTest extends ExecutionContext implements CasinoGameModel {

    private boolean betPlaced = false;
    private boolean gameRunning = false;
    private boolean resultDeclared = false;
    private double balance = 100.0;
    private double currentBet = 0.0;
    private boolean winResult = false;

    @Override
    public void v_WaitingForBet() {
        System.out.println("Состояние: Ожидание ставки");
        Assert.assertFalse(betPlaced);
        Assert.assertFalse(gameRunning);
    }

    @Override
    public void v_BetPlaced() {
        System.out.println("Состояние: Ставка сделана");
        Assert.assertTrue(betPlaced);
        Assert.assertFalse(gameRunning);
    }

    @Override
    public void v_GameRunning() {
        System.out.println("Состояние: Игра запущена");
        Assert.assertTrue(betPlaced);
        Assert.assertTrue(gameRunning);
    }

    @Override
    public void v_ResultDeclared() {
        System.out.println("Состояние: Результат объявлен");
        Assert.assertTrue(resultDeclared);
        Assert.assertFalse(gameRunning);
    }

    @Override
    public void e_PlaceBet() {
        System.out.println("Переход: Сделать ставку");
        if (hasSufficientBalance()) {
            currentBet = 10.0;
            balance -= currentBet;
            betPlaced = true;
            gameRunning = false;
            resultDeclared = false;
        }
    }

    @Override
    public void e_GameBet() {
        e_PlaceBet();
    }

    @Override
    public void e_CancelBet() {
        System.out.println("Переход: Отменить ставку");
        if (betPlaced) {
            balance += currentBet;
            currentBet = 0.0;
            betPlaced = false;
            gameRunning = false;
            resultDeclared = false;
        }
    }

    @Override
    public void e_StartGame() {
        System.out.println("Переход: Запустить игру");
        if (betPlaced) {
            gameRunning = true;
            resultDeclared = false;
        }
    }

    @Override
    public void e_LastGame() {
        e_StartGame();
    }

    @Override
    public void e_ResultToBot() {
        System.out.println("Переход: Результат в бота");
        if (gameRunning) {
            winResult = Math.random() > 0.5;
            resultDeclared = true;
            gameRunning = false;
            if (winResult) {
                balance += currentBet * 2;
            }
        }
    }

    @Override
    public boolean hasSufficientBalance() {
        return balance >= 10.0;
    }

    @Override
    public boolean isWin() {
        return winResult;
    }
}