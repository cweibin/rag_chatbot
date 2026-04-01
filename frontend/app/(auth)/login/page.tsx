'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Form, Input, Button, Typography, Divider, message } from 'antd';
import { UserOutlined, LockOutlined, GoogleOutlined } from '@ant-design/icons';
import { useAuthStore } from '@/stores';
import { Card } from '@/components/ui';
import Link from 'next/link';

const { Title, Text } = Typography;

interface LoginFormValues {
  username: string;
  password: string;
}

export default function LoginPage() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const login = useAuthStore((state) => state.login);

  const handleSubmit = async (values: LoginFormValues) => {
    setLoading(true);
    try {
      await login(values);
      message.success('Login successful!');
      router.push('/chat');
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Login failed';
      message.error(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleLogin = () => {
    // Implement Google OAuth login
    message.info('Google login coming soon');
  };

  return (
    <Card className="shadow-lg">
      <div className="text-center mb-6">
        <Title level={3} className="mb-2">
          Welcome back
        </Title>
        <Text type="secondary">
          Sign in to continue to your account
        </Text>
      </div>

      <Form
        name="login"
        layout="vertical"
        onFinish={handleSubmit}
        autoComplete="off"
        size="large"
      >
        <Form.Item
          name="username"
          rules={[
            { required: true, message: 'Please enter your username or email' },
          ]}
        >
          <Input
            prefix={<UserOutlined />}
            placeholder="Username or email"
            autoComplete="username"
          />
        </Form.Item>

        <Form.Item
          name="password"
          rules={[
            { required: true, message: 'Please enter your password' },
            { min: 6, message: 'Password must be at least 6 characters' },
          ]}
        >
          <Input.Password
            prefix={<LockOutlined />}
            placeholder="Password"
            autoComplete="current-password"
          />
        </Form.Item>

        <Form.Item>
          <div className="flex justify-between items-center">
            <Form.Item name="remember" valuePropName="checked" noStyle>
              {/* <Checkbox>Remember me</Checkbox> */}
            </Form.Item>
            <Link
              href="/forgot-password"
              className="text-primary-500 text-sm hover:text-primary-600"
            >
              Forgot password?
            </Link>
          </div>
        </Form.Item>

        <Form.Item>
          <Button
            type="primary"
            htmlType="submit"
            block
            loading={loading}
          >
            Sign In
          </Button>
        </Form.Item>
      </Form>

      <Divider plain>Or continue with</Divider>

      <Button
        block
        icon={<GoogleOutlined />}
        onClick={handleGoogleLogin}
        className="mb-4"
      >
        Continue with Google
      </Button>

      <div className="text-center">
        <Text type="secondary">
          Don&apos;t have an account?{' '}
          <Link
            href="/register"
            className="text-primary-500 hover:text-primary-600 font-medium"
          >
            Sign up
          </Link>
        </Text>
      </div>
    </Card>
  );
}
