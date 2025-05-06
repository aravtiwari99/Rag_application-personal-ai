<template>
  <div class="login-container">
    <h2>Login</h2>
    <form @submit.prevent="handleLogin">
      <div>
        <label for="email">Email</label>
        <input type="email" id="email" v-model="email" required />
      </div>
      <div>
        <label for="password">Password</label>
        <input type="password" id="password" v-model="password" required />
      </div>
      <div>
        <label for="designation">Designation</label>
        <select id="designation" v-model="designation" required>
          <option value="manager">Manager</option>
          <option value="others">Others</option>
        </select>
      </div>
      <button type="submit">Login</button>
    </form>
    <p v-if="errorMessage" class="error-message">{{ errorMessage }}</p>
    <p>Don't have an account? <a @click="switchToSignup">Sign up here</a></p>
  </div>
</template>

<script>
export default {
  data() {
    return {
      email: '',
      password: '',
      designation: '',
      errorMessage: ''
    };
  },
  methods: {
    async handleLogin() {
      try {
        const response = await fetch('http://127.0.0.1:8000/login', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            email: this.email,
            password: this.password,
            designation: this.designation
          })
        });

        if (response.ok) {
          const data = await response.json();
          alert('Login successful!');
          // Redirect based on designation
          if (this.designation === 'manager') {
            this.$router.push('/manager');
          } else {
            this.$router.push('/other-user');
          }
        } else {
          const errorData = await response.json();
          this.errorMessage = errorData.detail || 'Login failed.';
        }
      } catch (error) {
        this.errorMessage = 'An error occurred during login.';
      }
    },
    switchToSignup() {
      this.$router.push('/signup');
    }
  }
};
</script>

<style scoped>
.login-container {
  max-width: 400px;
  margin: 0 auto;
  padding: 20px;
  border: 1px solid #ccc;
  border-radius: 5px;
  box-shadow: 0 2px 5px rgba(0, 0, 0, 0.1);
}
.login-container h2 {
  text-align: center;
  margin-bottom: 20px;
}
.login-container form div {
  margin-bottom: 20px;
}
.login-container label {
  display: block;
  margin-bottom: 5px;
}
.login-container input,
.login-container select {
  width: 100%;
  padding: 8px;
  box-sizing: border-box;
}
.login-container button {
  width: 100%;
  padding: 10px;
  background-color: #007bff;
  color: white;
  border: none;
  border-radius: 5px;
  cursor: pointer;
}
.login-container button:hover {
  background-color: #0056b3;
}
.login-container p {
  text-align: center;
  margin-top: 20px;
}
.login-container a {
  color: #007bff;
  cursor: pointer;
}
.login-container a:hover {
  text-decoration: underline;
}
.error-message {
  color: red;
  text-align: center;
  margin-top: 10px;
}
</style>