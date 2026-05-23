from concurrent import futures

import grpc
import pytest

import user_pb2
import user_pb2_grpc
from user_service import UserService


@pytest.fixture
def grpc_stub():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))

    user_pb2_grpc.add_UserServiceServicer_to_server(
        UserService(),
        server
    )

    port = server.add_insecure_port("localhost:0")
    server.start()

    channel = grpc.insecure_channel(f"localhost:{port}")
    stub = user_pb2_grpc.UserServiceStub(channel)

    yield stub

    channel.close()
    server.stop(0)


def test_get_existing_user(grpc_stub):
    response = grpc_stub.GetUser(
        user_pb2.GetUserRequest(id=1)
    )

    assert response.id == 1
    assert response.name == "Mikhail"


def test_get_non_existing_user(grpc_stub):
    with pytest.raises(grpc.RpcError) as error:
        grpc_stub.GetUser(
            user_pb2.GetUserRequest(id=999)
        )

    assert error.value.code() == grpc.StatusCode.NOT_FOUND


def test_create_user(grpc_stub):
    response = grpc_stub.CreateUser(
        user_pb2.CreateUserRequest(
            name="Ivan",
            email="ivan@example.com"
        )
    )

    assert response.id > 0
    assert response.name == "Ivan"
    assert response.email == "ivan@example.com"


def test_create_user_with_empty_name(grpc_stub):
    with pytest.raises(grpc.RpcError) as error:
        grpc_stub.CreateUser(
            user_pb2.CreateUserRequest(
                name="",
                email="empty@example.com"
            )
        )

    assert error.value.code() == grpc.StatusCode.INVALID_ARGUMENT


def test_update_user(grpc_stub):
    response = grpc_stub.UpdateUser(
        user_pb2.UpdateUserRequest(
            id=1,
            name="Updated Mikhail",
            email="updated@example.com"
        )
    )

    assert response.id == 1
    assert response.name == "Updated Mikhail"
    assert response.email == "updated@example.com"


def test_delete_user(grpc_stub):
    response = grpc_stub.DeleteUser(
        user_pb2.DeleteUserRequest(id=1)
    )

    assert response.success is True


def test_list_users(grpc_stub):
    response = grpc_stub.ListUsers(
        user_pb2.Empty()
    )

    assert len(response.users) >= 1


def test_authorization_error(grpc_stub):
    with pytest.raises(grpc.RpcError) as error:
        grpc_stub.CheckAuth(
            user_pb2.AuthRequest(token="wrong-token")
        )

    assert error.value.code() == grpc.StatusCode.UNAUTHENTICATED


def test_request_timeout(grpc_stub):
    with pytest.raises(grpc.RpcError) as error:
        grpc_stub.SlowMethod(
            user_pb2.Empty(),
            timeout=0.1
        )

    assert error.value.code() == grpc.StatusCode.DEADLINE_EXCEEDED


def test_stream_users(grpc_stub):
    users = list(
        grpc_stub.StreamUsers(
            user_pb2.Empty()
        )
    )

    assert len(users) >= 1
    assert users[0].name == "Mikhail"