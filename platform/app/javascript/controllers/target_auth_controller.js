import { Controller } from "@hotwired/stimulus"

export default class extends Controller {
  static targets = ["panel", "email", "password", "loginUrl"]

  connect() {
    this.sync()
  }

  sync() {
    const enabled = this.authEnabled()

    this.emailTarget.required = enabled
    this.passwordTarget.required = enabled
    this.loginUrlTarget.required = enabled
  }

  authEnabled() {
    return [ this.emailTarget.value, this.passwordTarget.value, this.loginUrlTarget.value ]
      .some((value) => value.trim().length > 0)
  }

  toggle() {
    this.sync()
  }
}
