import { useState } from "react"
import { Link, Outlet, useRouterState } from "@tanstack/react-router"
import {
  Button,
  ButtonVariant,
  Masthead,
  MastheadMain,
  MastheadBrand,
  MastheadContent,
  Nav,
  NavItem,
  NavList,
  Page,
  PageSection,
} from "@patternfly/react-core"
import { MoonIcon, SunIcon } from "@patternfly/react-icons"
import { SignalMark } from "./SignalMark"
import { getTheme, toggleTheme, type Theme } from "../theme"

const CHAT_PATH = "/"
const SERVICES_PATH = "/services"

export function AppLayout() {
  const pathname = useRouterState({ select: (state) => state.location.pathname })
  const [theme, setTheme] = useState<Theme>(getTheme)
  return (
    <Page
      masthead={
        <Masthead>
          <MastheadMain>
            <MastheadBrand>
              <SignalMark />
              <span className="app-title">NOC Knowledge Assistant</span>
            </MastheadBrand>
          </MastheadMain>
          <MastheadContent>
            <Nav variant="horizontal" aria-label="Primary">
              <NavList>
                <NavItem itemId="chat" isActive={pathname === CHAT_PATH}>
                  <Link to={CHAT_PATH}>Chat</Link>
                </NavItem>
                <NavItem itemId="services" isActive={pathname === SERVICES_PATH}>
                  <Link to={SERVICES_PATH}>Services</Link>
                </NavItem>
              </NavList>
            </Nav>
            <Button
              variant={ButtonVariant.plain}
              className="app-theme-toggle"
              aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
              icon={theme === "dark" ? <SunIcon /> : <MoonIcon />}
              onClick={() => setTheme(toggleTheme())}
            />
          </MastheadContent>
        </Masthead>
      }
    >
      <PageSection isWidthLimited isFilled>
        <Outlet />
      </PageSection>
    </Page>
  )
}
