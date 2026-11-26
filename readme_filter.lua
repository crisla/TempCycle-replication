-- readme_filter.lua: styling helpers for README.md -> README.html
--   * task lists ("- [x] ...") become ☑/☐ lists (class "check")
--   * [placeholders] such as [Journal] or [X hours] get a yellow highlight
--   * tables are wrapped so they scroll on narrow screens

local CHECKED, UNCHECKED = "☒", "☐"

local function box_state(item)
  local first = item[1]
  if first and (first.t == "Plain" or first.t == "Para") then
    local s = first.content[1]
    if s and s.t == "Str" and (s.text == CHECKED or s.text == UNCHECKED) then
      return s.text == CHECKED, first
    end
  end
  return nil
end

function BulletList(list)
  for _, item in ipairs(list.content) do
    if box_state(item) == nil then return nil end
  end
  for _, item in ipairs(list.content) do
    local on, block = box_state(item)
    table.remove(block.content, 1)                       -- drop the box character
    if block.content[1] and block.content[1].t == "Space" then
      table.remove(block.content, 1)
    end
    local cls = on and {"box", "on"} or {"box"}
    block.content:insert(1, pandoc.Span({}, pandoc.Attr("", cls)))
  end
  return pandoc.Div({list}, pandoc.Attr("", {"check"}))
end

-- Wrap "[ ... ]" runs of plain text in <span class="ph">.
function Inlines(inlines)
  local out = pandoc.List()
  local i = 1
  while i <= #inlines do
    local el = inlines[i]
    if el.t == "Str" and el.text:sub(1, 1) == "[" then
      local j, found = i, nil
      while j <= #inlines and (inlines[j].t == "Str" or inlines[j].t == "Space") do
        if inlines[j].t == "Str" and inlines[j].text:find("]", 1, true) then
          found = j; break
        end
        j = j + 1
      end
      if found then
        local inner = pandoc.utils.stringify(pandoc.List({table.unpack(inlines, i, found)}))
        local before, ph, after = inner:match("^()(%b[])(.*)$")
        if ph and #ph > 2 then
          out:insert(pandoc.Span(pandoc.Str(ph), pandoc.Attr("", {"ph"})))
          if after ~= "" then out:insert(pandoc.Str(after)) end
          i = found + 1
          goto continue
        end
      end
    end
    out:insert(el)
    i = i + 1
    ::continue::
  end
  return out
end

-- In the HTML version, relative links to a README.md point to its README.html
-- (README.md keeps linking to the .md, which GitHub renders).
function Link(el)
  if not el.target:match("^%a[%w+.-]*:") then
    el.target = el.target:gsub("README%.md$", "README.html")
                         :gsub("README%.md#", "README.html#")
  end
  return el
end

function Table(tbl)
  return pandoc.Div({tbl}, pandoc.Attr("", {"table-wrap"}))
end
