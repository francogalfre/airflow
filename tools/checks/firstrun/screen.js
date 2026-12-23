ObjC.import("CoreGraphics");

const ONLY_ON_SCREEN_AND_NOT_DESKTOP = 1 | 16;
const events = Application("System Events");

function attempt(read) {
  try {
    const answer = read();
    return typeof answer === "string" ? answer : "";
  } catch (_) {
    return "";
  }
}

function identifier(element) {
  return attempt(() => element.attributes.byName("AXIdentifier").value());
}

function texts(element) {
  return [attempt(() => element.name()), attempt(() => element.value())];
}

// By position, because entireContents names a text by its words and two equal texts become the same one.
function inside(container) {
  try {
    const count = container.uiElements.length;
    return Array.from({ length: count }, (_, index) => container.uiElements.at(index)).flatMap((element) => [
      element,
      ...inside(element),
    ]);
  } catch (_) {
    return [];
  }
}

function contents(name) {
  try {
    const windows = events.processes.byName(name).windows;
    return Array.from({ length: windows.length }, (_, index) => windows.at(index)).flatMap(inside);
  } catch (_) {
    return [];
  }
}

function windowsFrontToBack() {
  const list = $.CGWindowListCopyWindowInfo(ONLY_ON_SCREEN_AND_NOT_DESKTOP, 0);
  return ObjC.deepUnwrap(ObjC.castRefToObject(list))
    .filter((window) => window.kCGWindowLayer === 0 && window.kCGWindowAlpha > 0)
    .map((window) => window.kCGWindowOwnerName);
}

function activeApplication() {
  return attempt(() => events.processes.whose({ frontmost: true })[0].name());
}

function read(name) {
  return contents(name).map((element) => {
    const [title, value] = texts(element);
    return { identifier: identifier(element), text: title || value };
  });
}

function press(name, wanted) {
  const button = contents(name).find(
    (element) => wanted.includes(identifier(element)) || wanted.includes(texts(element)[0]),
  );
  if (!button) return false;

  button.actions.byName("AXPress").perform();
  return true;
}

function role(element) {
  return attempt(() => element.role());
}

function sign(name, [account, password]) {
  const [accountField, passwordField] = contents(name)
    .filter((element) => role(element) === "AXTextField")
    .slice(-2);
  accountField.value = account;
  passwordField.focused = true;
  delay(1);
  events.keystroke(password);
  return true;
}

function run([command, name, ...wanted]) {
  const commands = {
    observe: () => ({ windows: windowsFrontToBack(), active: activeApplication() }),
    read: () => read(name),
    press: () => press(name, wanted),
    sign: () => sign(name, wanted),
  };

  return JSON.stringify(commands[command]());
}
