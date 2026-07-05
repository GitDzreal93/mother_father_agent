import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";
import { readFileSync } from "node:fs";
import { afterEach, describe, expect, test } from "vitest";
import { PersonaCard, Sidebar } from "./App.jsx";

const fatherPersona = {
  title: "先算清楚代价",
  stance: "谨慎",
  bullets: ["验证预算压力", "倒推最坏结果"]
};

const motherPersona = {
  title: "照顾真实感受",
  stance: "支持",
  bullets: ["确认内心期待", "看见长期满足感"]
};

afterEach(cleanup);

describe("PersonaCard", () => {
  test("shows the father sticker directly on the father card", () => {
    render(<PersonaCard kind="father" persona={fatherPersona} />);

    expect(screen.getByAltText("爸爸视角贴纸")).toHaveAttribute("src", expect.stringContaining("baba.png"));
  });

  test("shows the mother sticker directly on the mother card", () => {
    render(<PersonaCard kind="mother" persona={motherPersona} />);

    expect(screen.getByAltText("妈妈视角贴纸")).toHaveAttribute("src", expect.stringContaining("mama.png"));
  });

  test("opens father detail dialog with the father sticker", () => {
    render(<PersonaCard kind="father" persona={fatherPersona} />);

    fireEvent.click(screen.getByRole("button", { name: /打开爸爸理性视角详情/ }));

    expect(screen.getByRole("dialog", { name: /爸爸理性视角/ })).toBeInTheDocument();
    expect(screen.getByAltText("爸爸贴纸")).toHaveAttribute("src", expect.stringContaining("baba.png"));
  });

  test("opens mother detail dialog with the mother sticker", () => {
    render(<PersonaCard kind="mother" persona={motherPersona} />);

    fireEvent.click(screen.getByRole("button", { name: /打开妈妈感性视角详情/ }));

    expect(screen.getByRole("dialog", { name: /妈妈感性视角/ })).toBeInTheDocument();
    expect(screen.getByAltText("妈妈贴纸")).toHaveAttribute("src", expect.stringContaining("mama.png"));
  });
});

describe("Branding", () => {
  test("uses the app icon as the browser favicon", () => {
    const html = readFileSync("index.html", "utf8");

    expect(html).toContain('rel="icon"');
    expect(html).toContain('href="/favicon.png"');
  });

  test("uses the app icon in the sidebar brand mark", () => {
    render(
      <Sidebar
        activeDecision={0}
        decisions={[]}
        onSelectDecision={() => {}}
        view="decision"
        onViewChange={() => {}}
      />
    );

    expect(screen.getByAltText("Mother Father 图标")).toHaveAttribute("src", expect.stringContaining("icon.png"));
  });
});
